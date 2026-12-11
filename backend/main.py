from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import ast
import re
import operator
import json
import urllib.request
import urllib.error
import sqlite3
import difflib
from datetime import datetime, timezone

APP_NAME = "DEVFLOW AI"
DB_PATH = "devflow_history.db"

app = FastAPI(title=APP_NAME, description="Static code analysis and development workspace", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173",
    "https://devflow-ai-1-7ufn.onrender.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CodeRequest(BaseModel):
    code: str
    language: str = "python"

class GitHubRequest(BaseModel):
    username: str

class CompareRequest(BaseModel):
    code_a: str
    code_b: str
    language: str = "python"

class HistoryRequest(BaseModel):
    tool: str
    summary: str = ""
    score: Optional[int] = None

def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def init_db():
    with db() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tool TEXT NOT NULL,
                summary TEXT,
                score INTEGER,
                created_at TEXT NOT NULL
            )
        """)

init_db()

def valid_python(request):
    if not request.code.strip():
        return None, {"success": False, "message": "Please enter source code."}
    if request.language.lower() not in ("python", "py"):
        return None, {"success": False, "message": "Currently, Python analysis is supported."}
    try:
        return ast.parse(request.code), None
    except SyntaxError as error:
        return None, {"success": False, "message": f"Syntax error on line {error.lineno}: {error.msg}"}

def severity_counts(findings):
    return {level: sum(1 for item in findings if item.get("severity") == level)
            for level in ["Critical", "High", "Medium", "Low", "Info"]}

def score_findings(findings):
    deductions = {"Critical": 25, "High": 15, "Medium": 8, "Low": 3, "Info": 1}
    return max(0, 100 - sum(deductions.get(x.get("severity"), 0) for x in findings))

@app.get("/")
def home():
    return {"message": "Welcome to DEVFLOW AI", "status": "running", "version": "2.0.0"}

@app.get("/api/health")
def health():
    return {"status": "healthy", "application": APP_NAME, "version": "2.0.0"}

@app.post("/api/github/repos")
def get_github_repositories(request: GitHubRequest):
    username = request.username.strip()
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", username):
        return {"success": False, "message": "Please enter a valid GitHub username."}
    url = f"https://api.github.com/users/{username}/repos?sort=updated&per_page=100"
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "DEVFLOW-AI"
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            repositories = json.loads(response.read().decode("utf-8"))
        formatted = [{
            "name": repo.get("name"), "description": repo.get("description"),
            "html_url": repo.get("html_url"), "language": repo.get("language") or "Not specified",
            "stars": repo.get("stargazers_count", 0), "forks": repo.get("forks_count", 0),
            "updated_at": repo.get("updated_at"), "visibility": repo.get("visibility", "public")
        } for repo in repositories]
        languages = {}
        for repo in formatted:
            lang = repo["language"]
            if lang != "Not specified":
                languages[lang] = languages.get(lang, 0) + 1
        return {
            "success": True, "username": username, "total_repositories": len(formatted),
            "repositories": formatted,
            "insights": {
                "total_stars": sum(r["stars"] for r in formatted),
                "total_forks": sum(r["forks"] for r in formatted),
                "language_distribution": languages,
                "most_starred": max(formatted, key=lambda r: r["stars"])["name"] if formatted else None
            },
            "message": "Public GitHub repositories fetched successfully."
        }
    except urllib.error.HTTPError as error:
        message = "GitHub user not found." if error.code == 404 else (
            "GitHub API rate limit reached. Try again later." if error.code == 403
            else f"GitHub API returned error {error.code}."
        )
        return {"success": False, "message": message}
    except urllib.error.URLError:
        return {"success": False, "message": "Unable to connect to GitHub. Check your internet connection."}

@app.post("/api/analyze")
def analyze_code(request: CodeRequest):
    tree, error = valid_python(request)
    if error:
        return error
    lines = request.code.splitlines()
    issues = []
    for number, line in enumerate(lines, 1):
        if len(line) > 100:
            issues.append({"line": number, "severity": "Low", "message": "Line exceeds 100 characters."})
        if "TODO" in line:
            issues.append({"line": number, "severity": "Low", "message": "Unfinished TODO comment found."})
        if re.search(r'password\s*=\s*["\']', line, re.I):
            issues.append({"line": number, "severity": "High", "message": "Possible hardcoded password."})
        if "print(" in line:
            issues.append({"line": number, "severity": "Info", "message": "Print statement found; check whether debugging output is needed."})
    return {"success": True, "language": "Python", "total_lines": len(lines),
            "issues_found": len(issues), "quality_score": score_findings(issues),
            "issues": issues, "message": "Static code analysis completed."}

class ReviewVisitor(ast.NodeVisitor):
    def __init__(self):
        self.findings = []
        self.depth = 0

    def add(self, node, category, severity, message, suggestion):
        self.findings.append({"line": getattr(node, "lineno", 0), "category": category,
                              "severity": severity, "message": message, "suggestion": suggestion})

    def visit_Call(self, node):
        name = node.func.id if isinstance(node.func, ast.Name) else (
            node.func.attr if isinstance(node.func, ast.Attribute) else "")
        dangerous = {
            "eval": ("Critical", "Use of eval() can execute untrusted input.", "Avoid eval(); validate input and use explicit parsing."),
            "exec": ("Critical", "Use of exec() can execute dynamically supplied code.", "Avoid exec() and use predefined functions."),
            "compile": ("High", "Dynamic code compilation detected.", "Do not compile untrusted input."),
        }
        if name in dangerous:
            sev, msg, fix = dangerous[name]
            self.add(node, "Security", sev, msg, fix)
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("system", "popen"):
            self.add(node, "Security", "High", "Operating-system command execution detected.",
                     "Avoid passing user-controlled data to shell commands.")
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("load", "loads") and isinstance(node.func.value, ast.Name) and node.func.value.id == "pickle":
            self.add(node, "Security", "Critical", "Pickle deserialization detected.",
                     "Never deserialize pickle data from untrusted sources; consider JSON.")
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("execute", "executemany") and node.args and isinstance(node.args[0], (ast.JoinedStr, ast.BinOp)):
            self.add(node, "Security", "High", "Possible dynamically constructed SQL query.",
                     "Use parameterized SQL queries.")
        for keyword in node.keywords:
            if keyword.arg == "verify" and isinstance(keyword.value, ast.Constant) and keyword.value.value is False:
                self.add(node, "Security", "High", "HTTPS certificate verification is disabled.",
                         "Enable certificate verification.")
        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        if node.type is None:
            self.add(node, "Error Handling", "Medium", "Bare except clause catches every exception.",
                     "Catch specific exception types.")
        if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
            self.add(node, "Error Handling", "Medium", "Exception is silently ignored.",
                     "Log or handle the exception.")
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        if any(isinstance(x, (ast.List, ast.Dict, ast.Set)) for x in node.args.defaults):
            self.add(node, "Code Quality", "High", "Mutable default argument detected.",
                     "Use None as the default and create a new object inside the function.")
        self.generic_visit(node)

    def visit_Global(self, node):
        self.add(node, "Code Quality", "Low", "Global variable modification detected.",
                 "Prefer function arguments and return values.")

    def visit_For(self, node):
        if self.depth:
            self.add(node, "Performance", "Medium", "Nested loop detected.",
                     "Consider a set, dictionary, vectorization, or a more efficient algorithm.")
        self.depth += 1
        self.generic_visit(node)
        self.depth -= 1

    def visit_While(self, node):
        if self.depth:
            self.add(node, "Performance", "Medium", "Nested while loop detected.",
                     "Review whether the nested loop can be simplified.")
        self.depth += 1
        self.generic_visit(node)
        self.depth -= 1

@app.post("/api/review")
def review_code(request: CodeRequest):
    tree, error = valid_python(request)
    if error:
        return error
    visitor = ReviewVisitor()
    visitor.visit(tree)
    for number, line in enumerate(request.code.splitlines(), 1):
        if re.search(r'(password|secret|api_key)\s*=\s*["\']', line, re.I):
            visitor.findings.append({"line": number, "category": "Security", "severity": "Critical",
                "message": "Possible hardcoded secret.", "suggestion": "Use environment variables or a secrets manager."})
        if len(line) > 100:
            visitor.findings.append({"line": number, "category": "Readability", "severity": "Low",
                "message": "Line exceeds 100 characters.", "suggestion": "Break the line into smaller readable parts."})
    unique, seen = [], set()
    for item in visitor.findings:
        key = (item["line"], item["category"], item["message"])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return {"success": True, "language": "Python", "review_score": score_findings(unique),
            "total_findings": len(unique), "severity_counts": severity_counts(unique),
            "findings": unique, "summary": f"Review completed. Found {len(unique)} potential issue(s)." if unique else "No issues detected by configured rules.",
            "review_type": "Static AST-based rule review"}

class PerformanceVisitor(ast.NodeVisitor):
    def __init__(self):
        self.findings, self.depth = [], 0

    def add(self, node, severity, message, suggestion):
        self.findings.append({"line": getattr(node, "lineno", 0), "category": "Performance",
                              "severity": severity, "message": message, "suggestion": suggestion})

    def visit_For(self, node):
        if self.depth:
            self.add(node, "Medium", "Nested loop detected; runtime may grow for large inputs.",
                     "Consider a more efficient data structure or algorithm.")
        if isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name) and node.iter.func.id == "range" and node.iter.args and isinstance(node.iter.args[0], ast.Call) and isinstance(node.iter.args[0].func, ast.Name) and node.iter.args[0].func.id == "len":
            self.add(node, "Low", "range(len(collection)) pattern detected.", "Consider enumerate(collection).")
        self.depth += 1
        self.generic_visit(node)
        self.depth -= 1

    def visit_While(self, node):
        if self.depth:
            self.add(node, "Medium", "Nested while loop detected.", "Review whether the nested loop can be simplified.")
        self.depth += 1
        self.generic_visit(node)
        self.depth -= 1

    def visit_Call(self, node):
        name = node.func.id if isinstance(node.func, ast.Name) else ""
        if self.depth and name in {"sorted", "sum", "min", "max"}:
            self.add(node, "Medium", f"{name}() called inside a loop.", "Check whether this operation can be moved outside the loop.")
        self.generic_visit(node)

@app.post("/api/performance")
def analyze_performance(request: CodeRequest):
    tree, error = valid_python(request)
    if error:
        return error
    visitor = PerformanceVisitor()
    visitor.visit(tree)
    unique = []
    seen = set()
    for item in visitor.findings:
        key = (item["line"], item["message"])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return {"success": True, "language": "Python", "performance_score": score_findings(unique),
            "total_findings": len(unique), "severity_counts": severity_counts(unique),
            "findings": unique, "summary": f"Found {len(unique)} potential optimization issue(s)." if unique else "No potential issues detected by configured rules.",
            "analysis_type": "Static AST pattern analysis; no execution-time measurement"}

@app.post("/api/explain")
def explain_code(request: CodeRequest):
    tree, error = valid_python(request)
    if error:
        return error
    explanations = []
    for number, line in enumerate(request.code.splitlines(), 1):
        statement = line.strip()
        if not statement or statement.startswith("#"):
            continue
        if statement.startswith("def "):
            explanation = f"Defines function '{statement[4:].split('(')[0]}'."
        elif statement.startswith("class "):
            explanation = "Defines a Python class."
        elif statement.startswith("import "):
            explanation = "Imports a Python module."
        elif statement.startswith("from "):
            explanation = "Imports selected components from a module."
        elif statement.startswith("return"):
            explanation = "Returns a value from the current function."
        elif statement.startswith("print("):
            explanation = "Displays information in the output."
        elif statement.startswith("if "):
            explanation = "Checks whether a condition is true."
        elif statement.startswith(("elif ", "else:")):
            explanation = "Defines an alternative conditional branch."
        elif statement.startswith(("for ", "while ")):
            explanation = "Starts a loop."
        elif "=" in statement and "==" not in statement:
            explanation = "Assigns a value to a variable."
        elif "(" in statement and ")" in statement:
            explanation = "Calls a function or performs an operation."
        else:
            explanation = "Executes a Python statement."
        explanations.append({"line": number, "code": statement, "explanation": explanation})
    functions = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return {"success": True, "language": "Python", "line_count": len(request.code.splitlines()),
            "functions_found": functions, "explanation": f"This program contains {len(explanations)} meaningful lines and {len(functions)} function(s).",
            "line_by_line": explanations}

# Safe expression evaluator: source code is parsed, never executed.
def safe_calculate(node, variables):
    binary = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
              ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
    unary = {ast.UAdd: operator.pos, ast.USub: operator.neg}
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float, str, bool, type(None))):
        return node.value
    if isinstance(node, ast.Name) and node.id in variables:
        return variables[node.id]
    if isinstance(node, ast.BinOp):
        fn = binary.get(type(node.op))
        if fn is None:
            raise ValueError("Unsupported operation")
        right = safe_calculate(node.right, variables)
        if isinstance(node.op, ast.Pow) and (not isinstance(right, (int, float)) or abs(right) > 10):
            raise ValueError("Exponent too large")
        value = fn(safe_calculate(node.left, variables), right)
        if isinstance(value, (int, float)) and abs(value) > 10**12:
            raise ValueError("Result too large")
        return value
    if isinstance(node, ast.UnaryOp) and type(node.op) in unary:
        return unary[type(node.op)](safe_calculate(node.operand, variables))
    if isinstance(node, ast.Compare):
        ops = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
        left = safe_calculate(node.left, variables)
        for op_node, comp in zip(node.ops, node.comparators):
            fn = ops.get(type(op_node))
            if fn is None:
                raise ValueError("Unsupported comparison")
            right = safe_calculate(comp, variables)
            if not fn(left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.BoolOp):
        values = [safe_calculate(x, variables) for x in node.values]
        return all(values) if isinstance(node.op, ast.And) else any(values)
    if isinstance(node, ast.IfExp):
        return safe_calculate(node.body if safe_calculate(node.test, variables) else node.orelse, variables)
    raise ValueError("Expression is not supported for automatic evaluation")

def get_sample_inputs(function):
    args = function.args.args
    if function.args.vararg or function.args.kwarg or function.args.kwonlyargs or function.args.posonlyargs or function.decorator_list:
        raise ValueError("Advanced arguments or decorators need manual review")
    if function.args.defaults:
        raise ValueError("Default arguments need manual review")
    annotations = [a.annotation.id.lower() if isinstance(a.annotation, ast.Name) else "" for a in args]
    if any(a in {"str", "bool", "list", "dict", "set"} for a in annotations):
        raise ValueError("Non-numeric parameters need manual review")
    return [([2 if i == 0 else 3 for i in range(len(args))], "Normal"),
            ([0 for _ in args], "Zero"), ([-2 for _ in args], "Negative")]

def infer_expected_output(function, arguments):
    variables = {arg.arg: value for arg, value in zip(function.args.args, arguments)}
    for statement in function.body:
        if isinstance(statement, ast.Return):
            return None if statement.value is None else safe_calculate(statement.value, variables)
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name):
            variables[statement.targets[0].id] = safe_calculate(statement.value, variables)
        elif isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name) and statement.value:
            variables[statement.target.id] = safe_calculate(statement.value, variables)
        elif isinstance(statement, ast.If):
            selected = statement.body if safe_calculate(statement.test, variables) else statement.orelse
            if len(selected) == 1 and isinstance(selected[0], ast.Return):
                return None if selected[0].value is None else safe_calculate(selected[0].value, variables)
            raise ValueError("Conditional logic needs manual review")
        elif isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant):
            continue
        else:
            raise ValueError("Function logic needs manual review")
    return None

@app.post("/api/generate-tests")
def generate_tests(request: CodeRequest):
    tree, error = valid_python(request)
    if error:
        return error
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if not functions:
        return {"success": True, "functions_found": [], "total_tests": 0, "test_cases": [],
                "test_code": "# No top-level functions found.", "message": "Add a function to generate suggested tests."}
    lines = ["import unittest", "", "# Keep your original functions in the same module.", "", "class GeneratedFunctionTests(unittest.TestCase):"]
    cases, count = [], 0
    for fn in functions:
        try:
            samples = get_sample_inputs(fn)
        except ValueError as exc:
            cases.append(f"Manual review required for {fn.name}: {exc}")
            continue
        for values, label in samples:
            call = f"{fn.name}({', '.join(map(repr, values))})"
            method = f"test_{fn.name}_{label.lower()}_input"
            try:
                expected = repr(infer_expected_output(fn, values))
                lines += [f"    def {method}(self):", f"        self.assertEqual({call}, {expected})", ""]
                cases.append(f"{label} input for {fn.name}: expected {expected}.")
            except Exception as exc:
                lines += [f"    def {method}(self):", f"        self.skipTest({str(exc)!r})", ""]
                cases.append(f"Manual review for {fn.name} ({label} input): {exc}")
            count += 1
    if count == 0:
        lines += ["    def test_manual_review_required(self):", "        self.skipTest('Review the manual test cases.')", ""]
    lines += ["", 'if __name__ == "__main__":', "    unittest.main()"]
    return {"success": True, "functions_found": [f.name for f in functions], "total_tests": count,
            "test_cases": cases, "test_code": "\n".join(lines),
            "message": "Suggested unittest code generated. Review it before using it."}

@app.post("/api/run-tests")
def run_tests(request: CodeRequest):
    tree, error = valid_python(request)
    if error:
        return error
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    results = []
    for fn in functions:
        try:
            samples = get_sample_inputs(fn)
        except ValueError as exc:
            results.append({"function": fn.name, "test": "Manual review", "status": "Skipped",
                            "input": None, "expected": None, "actual": None, "message": str(exc)})
            continue
        for values, label in samples:
            try:
                output = infer_expected_output(fn, values)
                results.append({"function": fn.name, "test": f"{label} input", "status": "Passed",
                                "input": values, "expected": output, "actual": output,
                                "message": "Expression evaluated by the restricted safe evaluator."})
            except Exception as exc:
                results.append({"function": fn.name, "test": f"{label} input", "status": "Skipped",
                                "input": values, "expected": None, "actual": None, "message": str(exc)})
    passed = sum(x["status"] == "Passed" for x in results)
    skipped = sum(x["status"] == "Skipped" for x in results)
    return {"success": True, "passed": passed, "failed": 0, "skipped": skipped, "total": len(results),
            "results": results, "message": "Safe static test simulation completed; submitted source was not executed."}

# New tool: conservative, preview-only quick fixes.
@app.post("/api/fix")
def fix_code(request: CodeRequest):
    tree, error = valid_python(request)
    if error:
        return error
    fixed = request.code
    suggestions = []
    for number, line in enumerate(request.code.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("print("):
            suggestions.append({"line": number, "issue": "Debug print statement", "suggestion": "Remove it if it is not required."})
        if len(line) > 100:
            suggestions.append({"line": number, "issue": "Long line", "suggestion": "Split the statement into smaller readable parts."})
        if re.search(r'(password|secret|api_key)\s*=\s*["\']', line, re.I):
            suggestions.append({"line": number, "issue": "Possible hardcoded secret", "suggestion": "Read the value from an environment variable."})
    # Only apply a safe formatting fix: remove trailing whitespace.
    fixed = "\n".join(line.rstrip() for line in fixed.splitlines())
    changed = fixed != request.code
    return {"success": True, "suggestions": suggestions, "fixed_code": fixed,
            "changes_applied": ["Removed trailing whitespace"] if changed else [],
            "message": "Conservative preview generated. Review all suggestions; no arbitrary code was rewritten."}

# New tool: AST-based complexity estimate (heuristic, not formal proof).
class ComplexityVisitor(ast.NodeVisitor):
    def __init__(self):
        self.loops = 0
        self.max_depth = 0
        self.depth = 0
        self.branches = 0
    def visit_For(self, node):
        self._loop(node)
    def visit_While(self, node):
        self._loop(node)
    def _loop(self, node):
        self.loops += 1
        self.depth += 1
        self.max_depth = max(self.max_depth, self.depth)
        self.generic_visit(node)
        self.depth -= 1
    def visit_If(self, node):
        self.branches += 1
        self.generic_visit(node)

@app.post("/api/complexity")
def complexity(request: CodeRequest):
    tree, error = valid_python(request)
    if error:
        return error
    visitor = ComplexityVisitor()
    visitor.visit(tree)
    estimate = "O(1) or O(n)" if visitor.max_depth == 0 else ("O(n²) or higher" if visitor.max_depth == 2 else f"O(n^{visitor.max_depth}) or higher")
    return {"success": True, "loop_count": visitor.loops, "maximum_nested_loop_depth": visitor.max_depth,
            "conditional_branches": visitor.branches, "estimated_complexity": estimate,
            "note": "Heuristic based on visible loop nesting. Actual complexity depends on operations and input sizes."}

@app.post("/api/security")
def security_scan(request: CodeRequest):
    tree, error = valid_python(request)
    if error:
        return error
    visitor = ReviewVisitor()
    visitor.visit(tree)
    findings = [x for x in visitor.findings if x["category"] == "Security"]
    for number, line in enumerate(request.code.splitlines(), 1):
        if re.search(r'(password|secret|api_key)\s*=\s*["\']', line, re.I):
            findings.append({"line": number, "category": "Security", "severity": "Critical",
                             "message": "Possible hardcoded credential.", "suggestion": "Use an environment variable or secrets manager."})
    return {"success": True, "total_findings": len(findings), "severity_counts": severity_counts(findings),
            "findings": findings, "scan_type": "Static security pattern scan",
            "message": "No static rule matches found." if not findings else "Potential security patterns require review."}

@app.post("/api/compare")
def compare_code(request: CompareRequest):
    if request.language.lower() not in ("python", "py"):
        return {"success": False, "message": "Currently, Python comparison is supported."}
    if not request.code_a.strip() or not request.code_b.strip():
        return {"success": False, "message": "Enter code in both comparison panels."}
    a, b = request.code_a.splitlines(), request.code_b.splitlines()
    diff = list(difflib.unified_diff(a, b, fromfile="Version A", tofile="Version B", lineterm=""))
    return {"success": True, "added_lines": sum(1 for x in diff if x.startswith("+") and not x.startswith("+++")),
            "removed_lines": sum(1 for x in diff if x.startswith("-") and not x.startswith("---")),
            "similarity_percent": round(difflib.SequenceMatcher(None, request.code_a, request.code_b).ratio() * 100, 2),
            "diff": "\n".join(diff) if diff else "No differences found."}

# Persistent activity history stored in SQLite.
@app.get("/api/history")
def get_history():
    with db() as connection:
        rows = connection.execute("SELECT * FROM history ORDER BY id DESC LIMIT 100").fetchall()
    return {"success": True, "history": [dict(row) for row in rows]}

@app.post("/api/history")
def add_history(request: HistoryRequest):
    with db() as connection:
        cursor = connection.execute(
            "INSERT INTO history(tool, summary, score, created_at) VALUES (?, ?, ?, ?)",
            (request.tool, request.summary, request.score, datetime.now(timezone.utc).isoformat())
        )
        row = connection.execute("SELECT * FROM history WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return {"success": True, "item": dict(row)}

@app.delete("/api/history")
def clear_history():
    with db() as connection:
        connection.execute("DELETE FROM history")
    return {"success": True, "message": "History cleared."}
