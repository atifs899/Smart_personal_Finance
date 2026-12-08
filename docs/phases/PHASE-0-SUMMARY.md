# Phase 0 summary — Project bootstrap

**Branch** `phase/0-bootstrap`, from `main` at `395ba58`. Three local commits cover the scaffold (`48d8037`), implementation and tests (`8f852f0`), and this close-out (`docs: record Phase 0 verification and traceability`).

## What was built

The package skeleton establishes the layers used by later phases.
Frozen settings read the five PRD variables and reject invalid signing-secret lengths and numeric limits.
Shared application errors carry friendly messages and optional validation field names.
Clock helpers return local calendar dates and timezone-aware UTC timestamps.
Temporary test directories and generated test secrets isolate each test from local settings and data.
Git and Ruff use LF line endings across Windows and Linux.

## Files added / changed

| Files | Purpose |
|---|---|
| `.gitattributes`, `pyproject.toml` | LF policy, Ruff rules, strict pytest markers and finance coverage |
| `requirements.txt`, `requirements-dev.txt`, `README.md` | Dependency ranges, environment setup and test instructions |
| `finance/__init__.py` and seven subpackage initializers | Importable application layers |
| `.gitkeep` in `data/`, `pages/`, `scripts/`, `tests/integration/` | Keep empty directories in Git |
| `finance/config.py`, `finance/clock.py`, `finance/errors.py` | Environment validation, time and shared exceptions |
| `tests/conftest.py`, `tests/unit/test_{config,clock,errors}.py` | Isolated fixtures and boundary tests |
| `docs/TRACEABILITY.md`, this summary | Phase evidence for NFR-02 and NFR-07 |

## Requirements covered

NFR-02 and NFR-07 have Phase 0 evidence. Configuration follows PRD §3. Clock semantics follow §13. Rules R1, R8, R10 and T2 apply.

## Tests

| File | Tests added (collected) | Covers |
|---|---:|---|
| `tests/unit/test_config.py` | 11 | Defaults, overrides, secret boundaries and redaction, integer limits, invalid path, immutability and isolation |
| `tests/unit/test_clock.py` | 2 | Local date and timezone-aware UTC timestamp |
| `tests/unit/test_errors.py` | 7 | Five exception types and optional validation field |

Local environment setup and verification commands, run from the repository root on Windows:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\ruff format tests/unit/test_errors.py
cmd /d /c "call .venv\Scripts\activate.bat && ruff check . && ruff format --check . && pytest -q"
cmd /d /c "call .venv\Scripts\activate.bat && pytest --cov=finance --cov-report=term-missing --cov-report=xml --junitxml=test-results.xml"
.venv\Scripts\python -c "import finance"
```

Environment creation and installation succeeded on Python 3.14.10. Ruff formatted one test file. Final lint reported `All checks passed!`. The format check passed. Plain pytest reported `20 passed`. The workflow's coverage run reported `20 passed` and produced both XML reports. Coverage was 100% across all 39 executable statements, including every implemented finance module. The package import exited 0.

To activate and repeat the checks in **Windows Command Prompt**:

```bat
call .venv\Scripts\activate.bat
ruff check .
ruff format --check .
pytest -q
pytest --cov=finance --cov-report=term-missing --cov-report=xml --junitxml=test-results.xml
```

## Decisions and assumptions

The test fixture changes the working directory and sets the database path to the test's temporary directory. An explicitly blank database path raises `ConfigError`. Dependency ranges allow pip to resolve versions compatible with the interpreter. PowerShell blocked its activation script on this machine, so verification used Command Prompt activation.

## Deviations from the PRD or AGENTS.md

None.

## REVIEW-REQUIRED

Review `load_settings` for secret handling, numeric boundaries and the blank-path decision. Review `isolated_environment` for test isolation and the requirements files for dependency ranges.

## Known gaps / follow-ups

The local run used Windows and Python 3.14.10. The Linux Python 3.11/3.12 matrix awaits GitHub Actions. Cross-phase maintainability and traceability checks continue as the remaining layers are built.

## Explain it to the jury

- Change a configuration limit in `finance/config.py` and show its boundary tests.
- Explain how a temporary working directory keeps even relative default paths inside the test directory.
- Run the same lint, formatting and coverage commands used in CI.

## Ready for next phase?

Yes. Phase 0 passes local acceptance. Phase 1 requires a separate prompt and approved plan.
