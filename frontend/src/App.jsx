
import React, { useEffect, useState } from "react";
import "./App.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const tools = [
  { name: "Code Analyzer", icon: "⌘", color: "color-1", desc: "Detect coding issues and measure code quality." },
  { name: "AI Code Review", icon: "✧", color: "color-2", desc: "Review code using static quality and security rules." },
  { name: "Performance Analyzer", icon: "⚡", color: "color-3", desc: "Identify inefficient code patterns." },
  { name: "Code Explainer", icon: "⌨", color: "color-3", desc: "Understand Python code line by line." },
  { name: "Test Generator", icon: "✓", color: "color-4", desc: "Generate suggested test cases." },
  { name: "Code Fix Assistant", icon: "✦", color: "color-1", desc: "Preview conservative fixes and improvement suggestions." },
  { name: "Complexity Analyzer", icon: "⌁", color: "color-2", desc: "Estimate loop complexity using Python syntax analysis." },
  { name: "Security Scanner", icon: "♢", color: "color-4", desc: "Scan for common risky code patterns." },
  { name: "Code Comparison", icon: "⇄", color: "color-3", desc: "Compare two versions and view line differences." },
  { name: "GitHub Repositories", icon: "⌘", color: "color-2", desc: "Explore public repositories and account insights." },
  { name: "History", icon: "◷", color: "color-1", desc: "View saved activity from previous sessions." }
];

const sampleCode = `def calculate_total(price, quantity):
    total = price * quantity
    return total

print(calculate_total(100, 5))`;

function App() {
  const [active, setActive] = useState("Overview");
  const [code, setCode] = useState(sampleCode);
  const [codeB, setCodeB] = useState(sampleCode.replace("price * quantity", "price + quantity"));
  const [result, setResult] = useState(null);
  const [testResult, setTestResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [history, setHistory] = useState([]);
  const [githubUsername, setGithubUsername] = useState("");
  const [githubRepos, setGithubRepos] = useState([]);
  const [githubInsights, setGithubInsights] = useState(null);
  const [githubLoading, setGithubLoading] = useState(false);
  const [githubError, setGithubError] = useState("");
  const [githubSearched, setGithubSearched] = useState(false);
  const [githubProfile, setGithubProfile] = useState("");

  useEffect(() => {
    loadHistory();
  }, []);

  async function loadHistory() {
    try {
      const response = await fetch(`${API}/api/history`);
      const data = await response.json();

      if (response.ok && data.success) {
        setHistory(data.history || []);
      }
    } catch {
      // Backend may still be starting.
    }
  }

  async function saveActivity(tool, summary = "", score = null) {
    try {
      await fetch(`${API}/api/history`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tool, summary, score })
      });

      await loadHistory();
    } catch {
      setHistory(old => [
        { tool, summary, score, created_at: new Date().toISOString() },
        ...old
      ]);
    }
  }

  async function post(path, body) {
    const response = await fetch(`${API}/api/${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    });

    const data = await response.json();

    if (!response.ok || data.success === false) {
      throw new Error(data.message || "Request failed.");
    }

    return data;
  }

  async function runTool() {
    if (!code.trim()) {
      setError("Please enter Python code first.");
      return;
    }

    const routes = {
      "Code Analyzer": "analyze",
      "AI Code Review": "review",
      "Performance Analyzer": "performance",
      "Code Explainer": "explain",
      "Test Generator": "generate-tests",
      "Code Fix Assistant": "fix",
      "Complexity Analyzer": "complexity",
      "Security Scanner": "security"
    };

    setLoading(true);
    setError("");
    setResult(null);
    setTestResult(null);

    try {
      const data = await post(routes[active], {
        code,
        language: "python"
      });

      setResult(data);

      const score =
        data.quality_score ??
        data.review_score ??
        data.performance_score ??
        null;

      await saveActivity(
        active,
        data.summary || data.message || "Analysis completed",
        score
      );
    } catch (err) {
      setError(err.message || "Unable to connect to backend.");
    } finally {
      setLoading(false);
    }
  }

  async function runTests() {
    setLoading(true);
    setError("");
    setTestResult(null);

    try {
      const data = await post("run-tests", {
        code,
        language: "python"
      });

      setTestResult(data);
      await saveActivity("Test Simulation", data.message || "Simulation completed");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function compareCode() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const data = await post("compare", {
        code_a: code,
        code_b: codeB,
        language: "python"
      });

      setResult(data);
      await saveActivity("Code Comparison", `${data.similarity_percent}% similarity`);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function fetchRepositories() {
    if (!githubUsername.trim()) {
      setGithubError("Please enter a GitHub username.");
      return;
    }

    setGithubLoading(true);
    setGithubError("");
    setGithubRepos([]);
    setGithubInsights(null);
    setGithubSearched(false);

    try {
      const data = await post("github/repos", {
        username: githubUsername.trim()
      });

      setGithubRepos(data.repositories || []);
      setGithubInsights(data.insights || null);
      setGithubProfile(data.username || githubUsername);
      setGithubSearched(true);

      await saveActivity(
        "GitHub Repository Search",
        `${data.total_repositories} public repositories found`
      );

      if (!data.repositories?.length) {
        setGithubError("No public repositories were found.");
      }
    } catch (err) {
      setGithubError(err.message || "Unable to connect to GitHub.");
    } finally {
      setGithubLoading(false);
    }
  }

  async function clearHistory() {
    try {
      await fetch(`${API}/api/history`, { method: "DELETE" });
      setHistory([]);
    } catch {
      setError("Could not clear saved history. Check the backend.");
    }
  }

  function openTool(name) {
    setActive(name);
    setResult(null);
    setTestResult(null);
    setError("");
    setGithubError("");
  }

  // FIX: Apply the preview code and navigate to the editor.
  function applyFixPreview() {
    if (typeof result?.fixed_code !== "string") {
      setError("No valid preview code is available.");
      return;
    }

    setCode(result.fixed_code);
    setResult(null);
    setTestResult(null);
    setError("");
    setActive("Code Analyzer");
  }

  function exportReport() {
    const report = document.getElementById("devflow-report");

    if (!report) {
      window.print();
      return;
    }

    window.print();
  }

  function renderFindings(findings, label = "Findings") {
    return <>
      <h3>{label}</h3>

      {findings?.length ? findings.map((item, i) => (
        <div className="result-box" key={i}>
          <p><strong>Finding {i + 1} — Line {item.line}</strong></p>

          {item.category && (
            <p><strong>Category:</strong> {item.category}</p>
          )}

          {item.severity && (
            <p><strong>Severity:</strong> {item.severity}</p>
          )}

          <p><strong>Issue:</strong> {item.message}</p>
          <p><strong>Suggestion:</strong> {item.suggestion}</p>
        </div>
      )) : (
        <p>No matches were detected by the configured rules.</p>
      )}
    </>;
  }

  function renderResult() {
    if (!result) return null;

    return <div className="result-box" id="devflow-report">
      <p className="eyebrow">RESULTS</p>

      {active === "Code Analyzer" && <>
        <h3>Code Quality Results</h3>
        <p className="score">Quality Score: {result.quality_score}/100</p>
        <p>Total Lines: {result.total_lines} · Issues Found: {result.issues_found}</p>

        {result.issues?.length ? result.issues.map((x, i) => (
          <div key={i}>
            <p><strong>Line {x.line} — {x.severity}</strong></p>
            <p>{x.message}</p>
          </div>
        )) : <p>No issues detected!</p>}
      </>}

      {active === "AI Code Review" && <>
        <h3>Code Review Results</h3>
        <p className="score">Review Score: {result.review_score}/100</p>
        <p>{result.summary}</p>
        <p>Total Findings: {result.total_findings}</p>

        <div className="stats">
          {Object.entries(result.severity_counts || {}).map(([k, v]) => (
            <div className="stat-card" key={k}>
              <div className="stat-top">{k}</div>
              <h2>{v}</h2>
            </div>
          ))}
        </div>

        {renderFindings(result.findings, "Review Findings & Suggestions")}
        <small>Method: {result.review_type}. Static rule-based review; manual review is recommended.</small>
      </>}

      {active === "Performance Analyzer" && <>
        <h3>Performance Analysis</h3>
        <p className="score">Performance Score: {result.performance_score}/100</p>
        <p>{result.summary}</p>
        {renderFindings(result.findings, "Performance Findings")}
        <small>{result.analysis_type}. This does not measure actual execution time.</small>
      </>}

      {active === "Code Explainer" && <>
        <h3>Program Explanation</h3>
        <p>{result.explanation}</p>
        <p>Language: {result.language} · Lines: {result.line_count} · Functions: {result.functions_found?.length || 0}</p>

        <h3>Detected Functions</h3>
        <p>{result.functions_found?.join(", ") || "No functions detected."}</p>

        <h3>Line-by-Line Explanation</h3>
        {result.line_by_line?.map(x => (
          <div className="result-box" key={x.line}>
            <small>LINE {x.line}</small>
            <pre>{x.code}</pre>
            <p>{x.explanation}</p>
          </div>
        ))}
      </>}

      {active === "Test Generator" && <>
        <h3>Generated Test Cases</h3>
        <p>Functions: {result.functions_found?.length || 0} · Suggested tests: {result.total_tests || 0}</p>

        {result.test_cases?.map((x, i) => (
          <p key={i}>✓ {x}</p>
        ))}

        <h3>Generated Python Test Code</h3>
        <pre>{result.test_code}</pre>

        <button
          className="primary-btn"
          onClick={() => navigator.clipboard.writeText(result.test_code || "")}
        >
          Copy Test Code
        </button>

        <p>{result.message}</p>

        <button className="primary-btn" onClick={runTests} disabled={loading}>
          ▶ Run Safe Test Simulation
        </button>

        {testResult && <div className="result-box">
          <h3>Simulation Summary</h3>

          <div className="stats">
            <div className="stat-card">
              <div className="stat-top">Passed</div>
              <h2>{testResult.passed}</h2>
            </div>

            <div className="stat-card">
              <div className="stat-top">Failed</div>
              <h2>{testResult.failed}</h2>
            </div>

            <div className="stat-card">
              <div className="stat-top">Skipped</div>
              <h2>{testResult.skipped}</h2>
            </div>
          </div>

          {testResult.results?.map((x, i) => (
            <p key={i}>
              {x.function} — {x.test}: {x.status} · {x.message}
            </p>
          ))}

          <small>{testResult.message}</small>
        </div>}
      </>}

      {active === "Code Fix Assistant" && <>
        <h3>Code Fix Preview</h3>
        <p>{result.message}</p>

        <p>
          Changes applied: {result.changes_applied?.join(", ") || "None"}
        </p>

        {renderFindings(
          result.suggestions?.map(x => ({
            ...x,
            message: x.issue,
            severity: "Suggestion"
          })),
          "Suggested Improvements"
        )}

        <h3>Preview Code</h3>
        <pre>{result.fixed_code}</pre>

        <button
          className="primary-btn"
          onClick={applyFixPreview}
          disabled={typeof result.fixed_code !== "string"}
        >
          Use Preview in Editor
        </button>
      </>}

      {active === "Complexity Analyzer" && <>
        <h3>Complexity Estimate</h3>
        <p className="score">{result.estimated_complexity}</p>
        <p>
          Loops: {result.loop_count} · Maximum nested loop depth: {result.maximum_nested_loop_depth} · Conditional branches: {result.conditional_branches}
        </p>
        <small>{result.note}</small>
      </>}

      {active === "Security Scanner" && <>
        <h3>Security Scan Results</h3>
        <p className="score">Potential Findings: {result.total_findings}</p>

        <div className="stats">
          {Object.entries(result.severity_counts || {}).map(([k, v]) => (
            <div className="stat-card" key={k}>
              <div className="stat-top">{k}</div>
              <h2>{v}</h2>
            </div>
          ))}
        </div>

        {renderFindings(result.findings, "Security Findings")}
        <small>{result.scan_type}</small>
      </>}

      {active === "Code Comparison" && <>
        <h3>Comparison Results</h3>
        <p className="score">{result.similarity_percent}% Similarity</p>
        <p>Added lines: {result.added_lines} · Removed lines: {result.removed_lines}</p>
        <h3>Unified Difference</h3>
        <pre>{result.diff}</pre>
      </>}

      <div className="editor-actions" style={{ marginTop: 20 }}>
        <span>DEVFLOW AI · Analysis report</span>
        <button className="primary-btn" onClick={exportReport}>
          Export / Print Report
        </button>
      </div>

      <small>
        Report export opens your browser print dialog. Choose “Save as PDF” to create a PDF file.
      </small>
    </div>;
  }

  const codeTools = [
    "Code Analyzer",
    "AI Code Review",
    "Performance Analyzer",
    "Code Explainer",
    "Test Generator",
    "Code Fix Assistant",
    "Complexity Analyzer",
    "Security Scanner"
  ];

  return <div className="app">
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-icon">D</div>
        <div>
          <h2>DEVFLOW <span>AI</span></h2>
          <small>INTELLIGENT DEVELOPMENT</small>
        </div>
      </div>

      <p className="workspace-label">WORKSPACE</p>

      <nav>
        {[["Overview", "⌂"], ...tools.map(t => [t.name, t.icon])].map(([name, icon]) =>
          <button
            key={name}
            className={`nav-item ${active === name ? "selected" : ""}`}
            onClick={() => openTool(name)}
          >
            <span>{icon}</span>
            {name}
            {active === name && <i>●</i>}
          </button>
        )}
      </nav>

      <div className="sidebar-bottom">
        <div className="pro-card">
          <span className="sparkle">✦</span>
          <h3>Code Smarter</h3>
          <p>Your intelligent workspace for better software development.</p>
        </div>

        <div className="profile">
          <div className="avatar">H</div>
          <div>
            <b>Developer</b>
            <small>Personal Workspace</small>
          </div>
          <span>⋮</span>
        </div>
      </div>
    </aside>

    <main className="main">
      <header className="topbar">
        <div className="breadcrumb">
          Workspace <span>/</span> {active}
        </div>

        <div className="top-actions">
          <div className="status"><i></i> System Online</div>
          <div className="top-avatar">H</div>
        </div>
      </header>

      <div className="content">
        {active === "Overview" && <>
          <section className="welcome">
            <div>
              <p className="eyebrow">WELCOME TO YOUR WORKSPACE</p>
              <h1>Build Smarter with <span>DEVFLOW AI</span></h1>
              <p className="subtitle">
                Your intelligent companion for writing, analysing and understanding code.
              </p>
            </div>
            <div className="welcome-art">⌘</div>
          </section>

          <div className="section-heading">
            <h2>Workspace Overview</h2>
            <span>YOUR DEVELOPMENT SPACE</span>
          </div>

          <section className="stats">
            <div className="stat-card">
              <div className="stat-top">Development Tools <b>⌘</b></div>
              <h2>{tools.length}</h2>
              <small>Available workspace tools</small>
            </div>

            <div className="stat-card">
              <div className="stat-top">Saved Activities <b>✧</b></div>
              <h2>{history.length}</h2>
              <small>Stored in local SQLite database</small>
            </div>

            <div className="stat-card">
              <div className="stat-top">Backend Status <b>●</b></div>
              <h2>Online</h2>
              <small>API workspace configured</small>
            </div>
          </section>

          <div className="section-heading">
            <h2>Development Tools</h2>
            <span>EXPLORE YOUR TOOLS</span>
          </div>

          <section className="tools-grid">
            {tools.map(tool => (
              <button
                className="tool-card"
                key={tool.name}
                onClick={() => openTool(tool.name)}
              >
                <div className={`tool-icon ${tool.color}`}>{tool.icon}</div>
                <h3>{tool.name}</h3>
                <p>{tool.desc}</p>
                <span className="tool-link">Open Tool →</span>
              </button>
            ))}
          </section>

          <section className="quick-start">
            <div>
              <p className="eyebrow">READY TO BEGIN?</p>
              <h2>Start analysing your code</h2>
              <p>Find issues and understand your Python programs.</p>
            </div>

            <button onClick={() => openTool("Code Analyzer")}>
              Get Started →
            </button>
          </section>
        </>}

        {codeTools.includes(active) && <section className="workspace-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">DEVELOPMENT WORKSPACE</p>
              <h2>{active}</h2>
              <p>{tools.find(x => x.name === active)?.desc}</p>
            </div>
            <span className="language-badge">PYTHON</span>
          </div>

          <div className="editor-label">
            <span>SOURCE CODE</span>
            <span>{code.split("\n").length} LINES</span>
          </div>

          <textarea
            className="code-editor"
            value={code}
            onChange={e => setCode(e.target.value)}
            spellCheck="false"
            placeholder="Write or paste Python code here..."
          />

          <div className="editor-actions">
            <span>Python · Source Editor</span>

            <div>
              <button className="primary-btn" onClick={runTool} disabled={loading}>
                {loading ? "Processing..." : "Run Analysis →"}
              </button>

              <button
                className="primary-btn"
                style={{ marginLeft: 10 }}
                onClick={() => {
                  setCode("");
                  setResult(null);
                  setError("");
                }}
              >
                Clear
              </button>
            </div>
          </div>

          {error && <div className="result-box">
            <p style={{ color: "#ff8b9b" }}>{error}</p>
          </div>}

          {renderResult()}
        </section>}

        {active === "Code Comparison" && <section className="workspace-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">DEVELOPMENT WORKSPACE</p>
              <h2>Code Comparison</h2>
              <p>Compare two Python code versions using a line-based diff.</p>
            </div>
            <span className="language-badge">PYTHON</span>
          </div>

          <div className="stats" style={{ alignItems: "stretch" }}>
            <div style={{ flex: 1, minWidth: 0 }}>
              <p className="editor-label">VERSION A</p>
              <textarea
                className="code-editor"
                value={code}
                onChange={e => setCode(e.target.value)}
              />
            </div>

            <div style={{ flex: 1, minWidth: 0 }}>
              <p className="editor-label">VERSION B</p>
              <textarea
                className="code-editor"
                value={codeB}
                onChange={e => setCodeB(e.target.value)}
              />
            </div>
          </div>

          <button className="primary-btn" onClick={compareCode} disabled={loading}>
            {loading ? "Comparing..." : "Compare Versions →"}
          </button>

          {error && <div className="result-box"><p>{error}</p></div>}
          {renderResult()}
        </section>}

        {active === "GitHub Repositories" && <section className="workspace-panel github-box">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">DEVELOPMENT WORKSPACE</p>
              <h2>GitHub Workspace</h2>
              <p>Explore public repositories, language distribution and repository statistics.</p>
            </div>
            <span className="language-badge">GITHUB API</span>
          </div>

          <div className="github-symbol">⌘</div>
          <h2>Explore Repositories</h2>
          <p>Enter a GitHub username to discover public repositories and account insights.</p>

          <div style={{
            display: "flex",
            gap: 12,
            flexWrap: "wrap",
            marginTop: 25,
            marginBottom: 20
          }}>
            <input
              value={githubUsername}
              onChange={e => setGithubUsername(e.target.value)}
              onKeyDown={e => e.key === "Enter" && !githubLoading && fetchRepositories()}
              placeholder="Enter GitHub username"
              aria-label="GitHub username"
              style={{
                flex: "1 1 250px",
                minWidth: 0,
                padding: "13px 16px",
                borderRadius: 10,
                border: "1px solid rgba(167,139,250,.4)",
                background: "rgba(255,255,255,.06)",
                color: "inherit",
                fontSize: 15
              }}
            />

            <button className="primary-btn" onClick={fetchRepositories} disabled={githubLoading}>
              {githubLoading ? "Fetching..." : "Search Repositories →"}
            </button>
          </div>

          {githubError && <div className="result-box">
            <p style={{ color: "#ff8b9b" }}>{githubError}</p>
          </div>}

          {githubSearched && githubRepos.length > 0 && <>
            <div className="section-heading">
              <h2>Repository Results</h2>
              <span>{githubRepos.length} PUBLIC REPOSITORIES</span>
            </div>

            <div className="result-box">
              <p className="eyebrow">GITHUB ACCOUNT</p>
              <h3>{githubProfile}</h3>
              <p>Fetched {githubRepos.length} public repositories.</p>
            </div>

            {githubInsights && <div className="stats">
              <div className="stat-card">
                <div className="stat-top">Total Stars</div>
                <h2>{githubInsights.total_stars}</h2>
              </div>

              <div className="stat-card">
                <div className="stat-top">Total Forks</div>
                <h2>{githubInsights.total_forks}</h2>
              </div>

              <div className="stat-card">
                <div className="stat-top">Most Starred</div>
                <h2 style={{ fontSize: 18 }}>
                  {githubInsights.most_starred || "—"}
                </h2>
              </div>
            </div>}

            <div className="result-box">
              <h3>Language Distribution</h3>
              {Object.entries(githubInsights?.language_distribution || {}).map(([lang, count]) => (
                <p key={lang}>{lang}: {count} repositories</p>
              ))}
            </div>

            <div style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit,minmax(240px,1fr))",
              gap: 16
            }}>
              {githubRepos.map((repo, i) => (
                <div
                  className="result-box"
                  key={repo.html_url || i}
                  style={{
                    margin: 0,
                    display: "flex",
                    flexDirection: "column",
                    minWidth: 0
                  }}
                >
                  <p className="eyebrow">PUBLIC REPOSITORY</p>
                  <h3 style={{ overflowWrap: "anywhere" }}>{repo.name}</h3>
                  <p style={{ minHeight: 45 }}>
                    {repo.description || "No description provided."}
                  </p>

                  <div style={{
                    display: "flex",
                    flexWrap: "wrap",
                    gap: 12,
                    margin: "12px 0"
                  }}>
                    <span>● {repo.language}</span>
                    <span>★ {repo.stars}</span>
                    <span>⑂ {repo.forks}</span>
                  </div>

                  <small>
                    Updated: {repo.updated_at ? new Date(repo.updated_at).toLocaleDateString() : "—"}
                  </small>

                  <a
                    href={repo.html_url}
                    target="_blank"
                    rel="noreferrer"
                    style={{
                      marginTop: 18,
                      color: "#c4b5fd",
                      textDecoration: "none",
                      fontWeight: 600
                    }}
                  >
                    View on GitHub →
                  </a>
                </div>
              ))}
            </div>
          </>}

          <small>
            Only public repositories are displayed. Unauthenticated GitHub API rate limits may apply.
          </small>
        </section>}

        {active === "History" && <section className="workspace-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">RECENT ACTIVITY</p>
              <h2>Analysis History</h2>
              <p>Activity saved in the backend SQLite database.</p>
            </div>

            <button className="primary-btn" onClick={clearHistory}>
              Clear History
            </button>
          </div>

          {history.length ? history.map((item, i) => (
            <div className="result-box" key={item.id || i}>
              <h3>{item.tool}</h3>
              <p>{item.summary}</p>

              {item.score !== null && item.score !== undefined && (
                <p>Score: {item.score}/100</p>
              )}

              <small>
                {item.created_at ? new Date(item.created_at).toLocaleString() : ""}
              </small>
            </div>
          )) : (
            <p>No activity yet. Start by using a development tool.</p>
          )}
        </section>}

        <footer>
          <span>DEVFLOW AI © 2026</span>
          <span>Designed for smarter development</span>
        </footer>
      </div>
    </main>
  </div>;
}

export default App;
