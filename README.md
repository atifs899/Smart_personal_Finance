# Smart Personal Finance and Expense Management System

An offline, multi-user finance project for the SZABIST Larkana hackathon. The planned Streamlit dashboard lets students track fictional income, expenses, budgets and savings on one computer. Phase 0 provides settings, clocks, shared errors and the test environment. The UI comes in Phase 6.

## Stack

Python 3.11+, Streamlit, SQLite (Python standard library), PyJWT and bcrypt. Charts use Streamlit with pandas. Development tools are Ruff, pytest and pytest-cov.

## Set up on Windows

From the project root in PowerShell, run these commands once.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation scripts, open Command Prompt in the project root and run `call .venv\Scripts\activate.bat`. Run the checks below in that same window.

## Set up on Linux or macOS

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Settings come from the process environment. Before running application code, replace the example JWT secret in your private `.env` file with a random value at least 32 characters long. To load the simple `NAME=value` entries from that file into the current shell, run the command for your platform.

```powershell
Get-Content .env | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object {
    $name, $value = $_ -split '=', 2
    [Environment]::SetEnvironmentVariable($name, $value, 'Process')
}
```

```sh
set -a
. ./.env
set +a
```

## Run the checks

Activate the virtual environment in each new shell. Tests supply their own settings and use temporary paths.

```sh
ruff check .
ruff format --check .
pytest -q
pytest --cov=finance --cov-report=term-missing --cov-report=xml --junitxml=test-results.xml
python -c "import finance"
```

Project documentation to be completed in Phase 8.
