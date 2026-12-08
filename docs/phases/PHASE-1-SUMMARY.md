# Phase 1 summary — SQLite data layer

**Branch** `phase/1-data-layer`, based on the approved Phase 0 tip `f28db2f`. Four local commits cover the schema (`779cc7d`), domain helpers (`129b22b`), repositories (`bdfd09b`) and phase evidence (`docs: record Phase 1 verification and traceability`).

## What was built

SQLite stores users, categories, transactions and budgets using the PRD schema.
Every connection enables foreign keys. Schema initialization can be repeated while preserving existing rows.
The transaction context commits related writes together and rolls back a failed operation.
Money helpers validate positive amounts and convert them to exact integer minor units.
Calendar helpers validate local dates and produce inclusive daily, weekly, monthly and custom intervals.
Four repositories persist typed records and scope financial reads, updates, deletes and aggregates to the supplied owner.

## Files added / changed

| Files | Purpose |
|---|---|
| `finance/db/{schema.sql,connection.py,init_db.py}` | Tables, indexes, connection settings, transaction handling and initialization |
| `finance/models/{records,enums}.py` | User, Category, Transaction and Budget records, transaction directions and budget frequencies |
| `finance/domain/{money,periods}.py` | Exact cents, display formatting, date validation and inclusive periods |
| `finance/repositories/{user,category,transaction,budget}_repo.py`, `timestamps.py` | Parameterized queries and UTC timestamp storage |
| `tests/integration/conftest.py` and the seven test files below | Temporary SQLite database, owner fixtures and verification |
| `docs/TRACEABILITY.md`, this summary | Requirement mapping and Phase 1 evidence |

## Requirements covered

BR-01, BR-02 and BR-07 are implemented. Phase 1 supplies repository ownership for BR-06 and data-layer evidence for FR-03, FR-04, NFR-04, NFR-05 and NFR-08. Their service-level acceptance criteria span later phases.

## Tests

| File | New cases | Coverage |
|---|---:|---|
| `tests/unit/test_money.py` | 23 | Amount boundaries, exact conversions and signed display |
| `tests/unit/test_periods.py` | 14 | Strict dates, future transactions, leap years and inclusive bounds |
| `tests/integration/test_schema.py` | 15 | Repeat setup, foreign keys, rollback, checks, restrictions and unique scopes |
| `tests/integration/test_user_repo.py` | 4 | Identity lookup, duplicate identities and UTC storage |
| `tests/integration/test_category_repo.py` | 1 | Category CRUD, case-insensitive names and two-user isolation |
| `tests/integration/test_transaction_repo.py` | 2 | Transaction CRUD, date filters, ordering, ownership and integer totals |
| `tests/integration/test_budget_repo.py` | 1 | Budget CRUD, filters and owner isolation |

Windows Command Prompt, from the project root:

```bat
call .venv\Scripts\activate.bat
ruff check .
ruff format --check .
pytest -q
pytest --cov=finance --cov-report=term-missing --cov-report=xml --junitxml=test-results.xml
```

Ruff reported `All checks passed!` and a clean format check. Plain pytest and the workflow coverage command both reported `80 passed` (60 new cases, 20 from Phase 0). Total statement coverage was 99% (241/244). The lowest module was `finance/domain/periods.py` at 94%. Both XML reports were generated locally.

## Decisions and assumptions

The approved branch base is Phase 0. Schema initialization adds `IF NOT EXISTS` to the PRD DDL. Float input takes the BR-01 decimal-string conversion at the parsing boundary. Timestamps are stored as UTC ISO text. Inserts use SQLite's `RETURNING` clause (SQLite 3.35+).

## Deviations from the PRD or AGENTS.md

The approved interpretation of R5 permits the BR-01 float input conversion. Repository misses return `None` or zero affected rows per the Phase 1 contract. Subsequent services will translate these into domain errors.

## REVIEW-REQUIRED

- Review composite foreign keys, restricted deletes, budget uniqueness and the transaction boundary.
- Check every ownership predicate, including all three aggregate queries in `transaction_repo.py`.
- Review decimal validation and minor-unit conversions in `money.py`.
- The internal `User` record carries its stored password hash for authentication. Phase 2 must expose a separate hash-free public result.

## Known gaps / follow-ups

Verification ran on Windows with Python 3.14.10. Linux CI for this branch is pending. Coverage misses the upper calendar overflow and unsupported budget-frequency error paths in `periods.py`.

## Explain it to the jury

- Try assigning one user's category to another user's transaction. The composite foreign key rejects the write even if application validation is bypassed.
- Compare two users' spending over the same inclusive period. The aggregate query filters on owner before it groups the rows.
- Walk through the rollback test. A second connection sees the committed user and zero categories from the failed transaction.

## Ready for next phase?

Yes. Phase 1 passes local acceptance. Phase 2 authentication has its own plan gate.
