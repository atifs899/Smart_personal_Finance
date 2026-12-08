# Phase 7 summary — Demonstration dataset

**Branch:** `phase/2-auth-security` · **Commits:** `0f327e0` (`feat: add deterministic demo data seeder`)

## What was built
- Added a repeatable script that rebuilds a chosen SQLite database using only the existing auth, category, transaction, and budget services.
- Seeds fictional `demo_ayesha` and `demo_bilal` accounts with the shared demo password.
- Adds 40 transactions per user for August–November 2026 and two early-December records per user.
- Uses all eight required expense categories and monthly salary plus irregular income.
- Adds overall monthly budgets with savings targets, category budgets covering OK, WARNING, and EXCEEDED statuses, and one weekly budget.
- Uses fixed transaction dates and timestamps for repeatable seeded records.
- Prints account credentials with the `FICTIONAL / DEMO ONLY` label.
- Added a temp-database integration test for record counts, date coverage, budget statuses, printed credentials, and rebuilding twice.

## Files added / changed
- `scripts/seed_demo.py` — service-driven deterministic dataset generator with optional `--db-path`.
- `tests/integration/test_seed_demo.py` — isolated rebuild, counts, coverage, status, and idempotence test.
- `docs/TRACEABILITY.md` — links FR-10 demonstration data to the seeder and test.

## Requirements covered
PRD §10; FR-10; NFR-07; BR-01, BR-03, BR-05, BR-06, BR-09, BR-10, BR-11, BR-15, BR-16.

## Tests
| File | Tests added | Covers |
|---|---|---|
| `tests/integration/test_seed_demo.py` | `test_seed_demo_twice_rebuilds_expected_dataset` | Two users, 40+ transactions, eight expense categories, month coverage, salary, budgets/statuses, credentials, deterministic rebuild |

**Commands run and result:** `.venv\Scripts\ruff.exe format .` → 83 files left unchanged; `.venv\Scripts\ruff.exe check . --fix` → All checks passed; `.venv\Scripts\python.exe -m pytest -q` → 227 passed in 6.63s.
**Coverage (if run):** Not run.

## Decisions and assumptions
- The seed uses August–November 2026 as the four consecutive months ending November, followed by two December entries per account.
- The default output is the repository's `data/demo.db`; tests pass a path under `tmp_path`.
- Run the script as a module so the repository root is importable: `.venv\Scripts\python.exe -m scripts.seed_demo`.

## Deviations from the PRD or AGENTS.md
- No changes to existing services, schema, or dependencies.

## REVIEW-REQUIRED (human must read these)
- `scripts/seed_demo.py` — verify the fictional sample amounts and November budget thresholds are suitable for the demo.

## Known gaps / follow-ups
- None for the demo dataset task.

## Explain it to the jury (3–5 bullets)
- The script removes only the selected database file, installs the schema, and recreates the demo accounts.
- Every user-owned row is created through authenticated services, preserving validation and ownership rules.
- Fixed inputs and timestamps make the sample financial records reproducible.
- Budget examples are calculated from the same November expense values used to create the transactions.

## Ready for next phase?
Yes. The seed can rebuild the dataset into a temporary test path or the default demo path.
