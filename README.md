# Smart Personal Finance

A local, offline, multi-user finance app built for the SZABIST Larkana hackathon. It uses fictional data only and stores accounts, transactions, and budgets in SQLite.

## Features

- Register, sign in, and sign out with JWT-backed sessions.
- Record and filter income and expenses; manage categories.
- Review monthly summaries, recent transactions, and budget warnings.
- Create and track monthly and weekly budgets and savings targets.
- Explore category spending and monthly trends; export transactions to CSV.
- Load two fictional demo accounts and a deterministic sample dataset.

## Architecture

```mermaid
flowchart LR
    Browser --> Streamlit[Streamlit app and pages]
    Streamlit --> Services[Finance services]
    Services --> Domain[Pure finance rules]
    Services --> Repositories[SQLite repositories]
    Repositories --> SQLite[(Local SQLite database)]
```

## Prerequisites

- Python 3.11 or newer.
- PowerShell on Windows, or a POSIX shell on macOS/Linux.

## Setup and run — Windows PowerShell

From the project root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Replace `JWT_SECRET` in `.env` with a random value of at least 32 characters. Load the settings into this PowerShell session, then select the demo database:

```powershell
Get-Content .env | Where-Object { $_ -match '^[A-Z_]+=' } | ForEach-Object {
    $name, $value = $_ -split '=', 2
    [Environment]::SetEnvironmentVariable($name, $value, 'Process')
}
$env:FINANCE_DB_PATH = "data/demo.db"
python -m scripts.seed_demo
streamlit run app.py
```

Run tests with `pytest -q`. For the complete local checks, run `ruff format .`, `ruff check . --fix`, then `pytest -q`.

## Setup and run — macOS/Linux

From the project root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Replace `JWT_SECRET` in `.env` with a random value of at least 32 characters, then load the settings and seed the demo database:

```sh
set -a
. ./.env
set +a
export FINANCE_DB_PATH=data/demo.db
python -m scripts.seed_demo
streamlit run app.py
```

Run tests with `pytest -q`. For the complete local checks, run `ruff format .`, `ruff check . --fix`, then `pytest -q`.

## Demo credentials — FICTIONAL / DEMO ONLY

Both demo users share the fictional password `DemoFinance42!`.

- `demo_ayesha` — `ayesha@example.test`
- `demo_bilal` — `bilal@example.test`

The seed command rebuilds `data/demo.db`; run it again to restore the original sample data.

## Limitations

- One local calendar/time zone and one display currency; there is no currency conversion.
- Logout clears this browser session only; a copied token remains valid until it expires.
- There is no login rate limiting.
- The app has one user role and does not support account deletion or password reset.
- This project does not connect to banks, payment gateways, or external financial services.

## CI evidence

- Green CI run on `main`: `<add run URL>`
- Deliberately failing throw-away branch/PR run: `<add run URL>`
