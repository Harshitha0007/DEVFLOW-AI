# DEVFLOW AI  – Intelligent Development Workspace

DEVFLOW AI is a web-based development assistant designed to help developers understand, analyze, review, test, and improve their code through a collection of developer-focused tools.

It provides a unified workspace with tools for code analysis, code review, complexity estimation, security checks, test generation, and more.

## Features

- **Code Analyzer** – Analyzes code quality and identifies potential issues.
- **AI Code Review** – Reviews submitted code and highlights possible improvements.
- **Performance Analyzer** – Identifies potential performance-related patterns.
- **Code Explainer** – Helps users understand code and its functions.
- **Test Generator** – Suggests test cases for submitted code.
- **Code Fix Assistant** – Provides suggested code improvements.
- **Complexity Analyzer** – Estimates algorithmic complexity using code structure.
- **Security Scanner** – Checks for selected common security-related patterns.
- **Code Comparison** – Compares two code snippets and displays their differences.
- **GitHub Repository Viewer** – Fetches and displays public repositories using a GitHub username.
- **History** – Maintains a record of previous activities.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, JavaScript, CSS |
| Build Tool | Vite |
| Backend | Python, FastAPI |
| Data Validation | Pydantic |
| Database | SQLite |
| API | REST API |

## Project Structure

```text
DEVFLOW_AI/
│
├── backend/
│   └── main.py
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
├── requirements.txt
└── README.md
```

## Getting Started

### Prerequisites

Install the following before running the project:

- Python 3.13
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Harshitha0007/DEVFLOW-AI.git
cd DEVFLOW-AI
```

### 2. Set Up the Backend

Open a terminal in the project root:

```bash
cd backend
python -m venv venv
```

Activate the virtual environment on Windows:

```cmd
venv\Scripts\activate
```

Install the dependencies:

```bash
cd ..
pip install -r requirements.txt
```

Start the FastAPI server:

```bash
cd backend
uvicorn main:app --reload
```

Backend URL: `http://127.0.0.1:8000`

API documentation: `http://127.0.0.1:8000/docs`

### 3. Set Up the Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local development URL displayed by Vite, usually:

`http://localhost:5173`

Keep both backend and frontend terminals running while using the application.

## How It Works

1. Open the DEVFLOW AI workspace.
2. Select a development tool from the sidebar.
3. Enter or paste your code where required.
4. Run the selected analysis or assistance feature.
5. Review the results and suggested improvements.

## Important Notes

- Analysis results are based on the application's configured checks and heuristics.
- Complexity estimates are approximations, not formal proofs of algorithmic complexity.
- Performance analysis identifies potential issues; it does not measure actual execution time.
- Security scanning is limited to configured checks and is not a complete security audit.
- Generated test cases are suggestions and may need manual verification.
- Test simulation does not execute arbitrary user-submitted code.
- GitHub repository lookup is intended for public repositories and may be subject to API rate limits.

Always review suggested changes and test code before using it in a production environment.

## Future Enhancements

- Integration with external AI models for deeper code assistance.
- Support for additional programming languages.
- More comprehensive static analysis.
- Advanced debugging and code optimization tools.
- Improved testing and reporting capabilities.

## Author

**Harshitha M**

GitHub: [@Harshitha0007](https://github.com/Harshitha0007)

Project Repository: [DEVFLOW AI 2.0](https://github.com/Harshitha0007/DEVFLOW-AI)

---

*DEVFLOW AI – Making software development more understandable, organized, and accessible.*

## System Architecture

```mermaid
flowchart TD
    A[Developer / User] --> B[React Frontend]
    B --> C[FastAPI Backend]
    C --> D[Code Analysis]
    C --> E[AI Code Review]
    C --> F[Security Scanner]
    C --> G[Test Generator]
    C --> H[Complexity Analyzer]
    C --> I[Code Explainer]
    C --> J[Code Fix Assistant]
    C --> K[Performance Analyzer]
    C --> L[Code Comparison]
    C --> M[GitHub Repository Viewer]
    C --> N[SQLite Database]
    N --> O[Activity History]
    D --> P[Results Displayed in Frontend]
    E --> P
    F --> P
    G --> P
    H --> P
    I --> P
    J --> P
    K --> P
    L --> P
    M --> P