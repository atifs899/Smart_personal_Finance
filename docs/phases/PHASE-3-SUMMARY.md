# Phase 3 summary — Categories and transactions

**Branch:** `phase/2-auth-security` · **Commits:** `82f61b9`, `1b80f63`, plus Phase 3 close-out

## What was built
Added owner-scoped category CRUD (`create_category`, `get_category`, `update_category`, `delete_category`) in `finance/services/category_service.py` with `is_used` in `finance/repositories/category_repo.py`.
Added `finance/services/transaction_service.py` (`create_transaction`, `get_transaction`, `update_transaction`, `delete_transaction`, `list_transactions`) reusing `domain/money.py`, `domain/periods.py`, and `finance/clock.py`.
Updated `transaction_repo.list_for_user` to support independent `start` and `end` bounds in parameterized SQL, always filtered by `user_id` and sorted by `txn_date DESC, id DESC`.

## Tests
- `tests/integration/test_category_repo.py` (+1) and `tests/integration/test_category_service.py` (+16): name length 0/1/40/41, trimming, case-insensitive duplicates, usage blocks on kind change/delete, cross-user `NotFoundError` parity.
- `tests/integration/test_transaction_service.py` (+16): BR-01 amounts, BR-02 dates, BR-03 type match, description 200/201, CRUD + `updated_at`, list filters/ordering, cross-user isolation.
**Commands run and result:** `ruff check .` (pass) · `ruff format --check .` (60 files formatted) · `pytest -q` -> `179 passed in 3.06s` (146 prior + 33 new).

## Decisions and assumptions
- `conn` follows `ctx` in all service signatures; `list_transactions` rejects `start > end` with `ValidationError`, and `description` is checked up to 200 raw chars (`None` allowed).
- Filtering `list_transactions` by another user's `category_id` returns `[]` without leaking category existence.

## REVIEW-REQUIRED (human must read these)
- `finance/services/category_service.py` & `finance/repositories/category_repo.py:is_used` — verify `NotFoundError` parity, `COLLATE NOCASE` uniqueness, and usage checks.
- `finance/services/transaction_service.py` & `finance/repositories/transaction_repo.py:list_for_user` — verify ownership filters, BR-01..03 validation order, and rejected-update immutability.

## Explain it to the jury
- Every service takes `ctx` first, validates inputs with `domain/` helpers, and passes `ctx.user_id` to repositories so foreign and missing IDs yield the same `NotFoundError`.
- Category `kind` changes and deletes check `transactions` and `budgets` first; `update_transaction` validates ownership and category kind before writing any SQL.
- `list_transactions` binds `:start`, `:end`, `:kind`, and `:category` as SQLite parameters with `ORDER BY txn_date DESC, id DESC`.
