# PRD — Smart Personal Finance and Expense Management System

SZABIST Larkana CS Hackathon, Fall 2026 · Version 1.0
This document is the single source of truth for requirements. IDs (FR-xx, NFR-xx, BR-xx) are used in code docstrings, tests and `docs/TRACEABILITY.md`.

---

## 1. Overview and goals

Individuals record income and expenses but cannot see spending patterns, budget overruns or savings. This app lets each user record transactions, set category budgets and savings targets, and review summaries and analytics — locally, offline, for multiple users on one machine.

**Goals**
1. Correct financial calculations derived from persisted data.
2. Strict per-user privacy (no cross-user reads, writes, exports or error leaks).
3. Clean layered architecture that is easy to explain and modify live.
4. Automated unit + integration tests, run by GitHub Actions on every push and PR.

**Primary user:** a student/young professional with no financial expertise (NFR-01).

## 2. Scope

**In scope:** registration/login/logout, JWT auth, categories, income/expense transactions (create, view, update, delete), weekly/monthly budgets (overall and per category) with optional savings target, summaries, budget monitoring and warnings, analytics, CSV/report export, Streamlit dashboard, demo dataset for two users, tests, CI.

**Optional (only if time allows, Phase 9):** recurring transactions (FR-09).

**Out of scope:** cloud/hosting, bank linking, payment gateways, third-party or live-rate APIs, AI/ML prediction, mobile/web beyond Streamlit, tax or investment advice, real financial data, account deletion, password reset by email.

## 3. Architecture

Layered (see `AGENTS.md` §3 for the folder layout and dependency direction):

| Layer | Responsibility |
|---|---|
| Presentation — `app.py`, `pages/` | Streamlit forms, tables, charts, session handling. No SQL, no business rules. |
| Application services — `finance/services/` | Use-case orchestration, validation, authorization (`AuthContext`), transactions. |
| Domain — `finance/domain/` | Pure functions: money parsing, periods, summary and budget calculations. |
| Security — `finance/security/` | Password hashing, JWT issue/verify, `AuthContext`. |
| Data access — `finance/repositories/`, `finance/db/` | SQL only; every user-owned query filtered by `user_id`. |

**Environment variables** (see `.env.example`)

| Name | Default | Rule |
|---|---|---|
| `JWT_SECRET` | none (required) | ≥ 32 chars; app refuses to start otherwise |
| `JWT_TTL_MINUTES` | 60 | integer 1–1440 |
| `FINANCE_DB_PATH` | `data/finance.db` | SQLite file path |
| `BCRYPT_ROUNDS` | 12 | integer 4–15 (CI/tests use 4 for speed) |
| `CURRENCY` | `PKR` | display label only |

## 4. Data model (SQLite)

Dates are `TEXT` in ISO `YYYY-MM-DD`; timestamps are ISO-8601 UTC `TEXT`. Foreign keys are ON (`PRAGMA foreign_keys = ON` on every connection).

```sql
CREATE TABLE users (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
  email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user')),
  created_at    TEXT NOT NULL
);

CREATE TABLE categories (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id    INTEGER NOT NULL REFERENCES users(id),
  name       TEXT NOT NULL COLLATE NOCASE,
  kind       TEXT NOT NULL CHECK (kind IN ('INCOME','EXPENSE')),
  created_at TEXT NOT NULL,
  UNIQUE (user_id, name),
  UNIQUE (id, user_id)                      -- parent key for composite FKs
);

CREATE TABLE transactions (
  id           INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id      INTEGER NOT NULL REFERENCES users(id),
  category_id  INTEGER NOT NULL,
  type         TEXT NOT NULL CHECK (type IN ('INCOME','EXPENSE')),
  amount_minor INTEGER NOT NULL CHECK (amount_minor > 0),
  txn_date     TEXT NOT NULL,
  description  TEXT CHECK (description IS NULL OR length(description) <= 200),
  created_at   TEXT NOT NULL,
  updated_at   TEXT NOT NULL,
  FOREIGN KEY (category_id, user_id) REFERENCES categories (id, user_id) ON DELETE RESTRICT
);
CREATE INDEX idx_txn_user_date     ON transactions (user_id, txn_date);
CREATE INDEX idx_txn_user_category ON transactions (user_id, category_id);

CREATE TABLE budgets (
  id                   INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id              INTEGER NOT NULL REFERENCES users(id),
  period_type          TEXT NOT NULL CHECK (period_type IN ('WEEKLY','MONTHLY')),
  period_start         TEXT NOT NULL,        -- Monday (weekly) or day 1 (monthly)
  category_id          INTEGER,              -- NULL = overall budget
  allocated_minor      INTEGER NOT NULL CHECK (allocated_minor > 0),
  savings_target_minor INTEGER CHECK (savings_target_minor IS NULL OR savings_target_minor >= 0),
  created_at           TEXT NOT NULL,
  updated_at           TEXT NOT NULL,
  FOREIGN KEY (category_id, user_id) REFERENCES categories (id, user_id) ON DELETE RESTRICT,
  CHECK (savings_target_minor IS NULL OR category_id IS NULL)   -- target only on overall budgets
);
CREATE UNIQUE INDEX uq_budget_scope
  ON budgets (user_id, period_type, period_start, COALESCE(category_id, 0));
```

The composite foreign keys make it **impossible at the database level** for a transaction or budget to reference another user's category (FR-04, NFR-05, NFR-08).

Optional, Phase 9 only: `recurring_rules(id, user_id, category_id, type, amount_minor, description, frequency CHECK IN ('WEEKLY','MONTHLY'), start_date, next_due_date, end_date NULL, active)` with the same composite FK.

## 5. Business rules (testable)

| ID | Rule |
|---|---|
| **BR-01 Amount** | Accept `int`, `str`, `Decimal` (and `float` only via `Decimal(str(x))`). Reject `bool`, `None`, NaN, infinity, non-numeric text, ≤ 0, more than 2 decimal places, or > 999,999,999.99. Stored as integer minor units (×100). |
| **BR-02 Dates** | Valid ISO date, not before `2000-01-01`, and for transactions not after today. Dates carry no time-of-day or time zone (one local calendar; see §13). |
| **BR-03 Type match** | A transaction's `type` must equal its category's `kind`. |
| **BR-04 Categories** | Name trimmed, 1–40 chars, unique per user (case-insensitive). Cannot be deleted while any transaction or budget uses it (`ConflictError`). `kind` cannot change once the category has transactions or budgets. Renaming is allowed. |
| **BR-05 Default categories** | Created for each new user at registration, in the same DB transaction as the user. Income: Salary, Freelance, Other Income. Expense: Food, Transport, Rent, Utilities, Entertainment, Health, Education, Shopping, Other Expense. |
| **BR-06 Ownership** | Every read/write is filtered by `ctx.user_id`. A foreign or missing id → `NotFoundError` with the same message either way. |
| **BR-07 Periods** | DAY = one date. WEEK = Monday–Sunday. MONTH = calendar month. CUSTOM = `[start, end]` inclusive with `start ≤ end`. All bounds inclusive. |
| **BR-08 Summary** | `total_income`, `total_expense`, `net_balance = income − expense` (may be negative), `savings = max(net_balance, 0)`, `savings_rate = savings / income` (`None` if income is 0). |
| **BR-09 Budgets** | Types WEEKLY/MONTHLY. The service normalizes any given date to the period start (Monday / day 1). Overall budget (no category) covers all expenses; category budget covers only that EXPENSE category owned by the user. `allocated > 0`. One budget per (period type, period start, category). `savings_target` optional, ≥ 0, overall budgets only. |
| **BR-10 Utilization** | `spent` = sum of EXPENSE transactions in the budget period (category budgets: that category only). `utilization_pct = spent / allocated × 100`, rounded to 2 dp (HALF_UP) for display. `remaining = allocated − spent` (may be negative). **Status is computed from exact Decimal comparison, not the rounded value:** `OK` < 80% · `WARNING` ≥ 80% and < 100% · `REACHED` = 100% · `EXCEEDED` > 100%. If `allocated == 0` (defensive): `utilization_pct = None`; status `EXCEEDED` if `spent > 0` else `OK`. The 80% threshold is a named constant. |
| **BR-11 Savings progress** | Overall budget with a target: `progress_pct = savings_in_period / target × 100`; `None` when no target or target is 0. |
| **BR-12 Analytics** | Category breakdown = expense per category with share of total expense (%); period summaries per week or month inside a period; monthly trend for the last N months (default 6), months with no data show 0. |
| **BR-13 Export** | CSV contains only the authenticated user's transactions in the selected period plus a header row. Cells starting with `=`, `+`, `-` or `@` are prefixed with `'` (CSV formula-injection protection). |
| **BR-14 Recurring (optional)** | Frequency WEEKLY/MONTHLY from `start_date`; monthly on a day > month length uses the last day of that month; expected occurrences listed up to a given date; occurrences are *displayed or generated explicitly by the user*, never silently. |
| **BR-15 Accounts** | Username 3–30 chars `[A-Za-z0-9_]`; email matches a simple `local@domain.tld` pattern, ≤ 254 chars; password 8–72 bytes with ≥ 1 letter and ≥ 1 digit. Username and email are each unique case-insensitively (`ConflictError`). |
| **BR-16 JWT** | See §8. |

## 6. Functional requirements and acceptance criteria

**FR-01 Account management** — register, log in, log out.
- AC1 Valid registration creates the user, a bcrypt hash (`$2…`), and the default categories (BR-05) atomically.
- AC2 Invalid input → `ValidationError` naming the field; duplicate username/email (any letter case) → `ConflictError`, no extra row.
- AC3 Wrong password and unknown username return the identical `AuthenticationError` message.
- AC4 Logout clears the session token in the UI (tokens are stateless; limitation documented in §13).

**FR-02 JWT authentication** — see §8. AC: signed token on login; signature, expiry, issuer and required claims validated on every protected operation.

**FR-03 Transaction management** — create, view, list, update, delete.
- AC1 Requires amount, date, category, type (BR-01…03); description optional.
- AC2 List supports filters: date range, type, category; sorted by date desc, then id desc.
- AC3 Update/delete of another user's transaction → `NotFoundError`; a failed update leaves the row unchanged.

**FR-04 Category management** — create, list, rename, delete (BR-04). AC: referencing another user's or a non-existent category → `NotFoundError`; DB composite FK is the second line of defense.

**FR-05 Budget management** — create, list, update, delete budgets (BR-09). AC: duplicate scope → `ConflictError`; INCOME category or foreign category → rejected; target on a category budget → rejected.

**FR-06 Financial calculations** — summary for a day, month or custom period (BR-07, BR-08). AC: values derive from persisted rows; empty period returns zeros.

**FR-07 Budget monitoring** — utilization and status for each budget active in a period (BR-10), plus a list of warnings (`WARNING`, `REACHED`, `EXCEEDED`). AC: changing or deleting a transaction changes the result on the next call.

**FR-08 Spending analytics** — category breakdown, period summaries, trends (BR-12).

**FR-09 Recurring transactions (optional)** — BR-14. Phase 9 only.

**FR-10 Multi-user dashboard** — Streamlit pages (§9). AC: every page validates the token on each rerun; invalid/expired token → login prompt, no data rendered; all authorization lives in services.

**FR-11 Data export and reports** — CSV export and a Markdown/text report for a selected period (BR-13). AC: only the authenticated user's rows; report totals equal `FR-06` totals for the same period.

## 7. Non-functional requirements

| ID | How it is met |
|---|---|
| NFR-01 Usability | Plain-language labels, default categories, inline validation messages, confirm before delete, sensible default period (current month). |
| NFR-02 Maintainability | Layered structure; no SQL in pages; no business rules in repositories. |
| NFR-03 Modularity | Separate services: auth, category, transaction, budget, summary, analytics, report. |
| NFR-04 Reliability | Central validation (BR-01…02, 15); safe handling of empty data, zero budgets, duplicates, malformed tokens. |
| NFR-05 Data integrity | FK + composite FK + CHECK + unique indexes; multi-step writes in one DB transaction; calculations always read from the DB. |
| NFR-06 Portability | README with clean-machine steps for Windows/macOS/Linux; pinned dependency ranges; no external services. |
| NFR-07 Traceability | `docs/TRACEABILITY.md` maps requirement → design → module → test. |
| NFR-08 Privacy | User-scoped queries, `NotFoundError` for foreign ids, generic auth errors, scoped export, no sensitive data in logs or error text. |

## 8. Security design

**Password hashing:** `bcrypt`, cost from `BCRYPT_ROUNDS`; reject passwords over 72 bytes (bcrypt limit). For unknown usernames, login still runs a dummy hash check to reduce timing differences.

**JWT (BR-16)**
- Algorithm HS256; secret from `JWT_SECRET`.
- Claims: `sub` (user id as string), `iat`, `exp` (= `iat` + `JWT_TTL_MINUTES`), `iss` = `smart-finance-local`, `jti` (random UUID hex). No email, username or other personal data in the token.
- Verification: `jwt.decode(..., algorithms=["HS256"], issuer="smart-finance-local", options={"require": ["exp","iat","sub","iss","jti"]})`, no leeway. Reject: missing, empty, malformed, bad signature, expired, wrong issuer, missing claims, `alg: none`, `sub` not an integer, or `sub` referring to a user that no longer exists.
- Any failure → `AuthenticationError` (expired tokens use a "session expired" message, everything else a generic "invalid session" message).
- The validated result is an `AuthContext(user_id, issued_at, expires_at)` passed to every service.

**Session handling:** the token lives in `st.session_state` only (not in URLs or files).

## 9. Streamlit pages

| Page | Contents |
|---|---|
| `app.py` | Login / Register tabs; logout button when signed in. |
| `pages/1_Dashboard.py` | Current-month summary cards, budget status with warnings, recent transactions. |
| `pages/2_Transactions.py` | Add / edit / delete transactions, filters, category management. |
| `pages/3_Budgets.py` | Create/edit/delete budgets and savings target; utilization bars with status. |
| `pages/4_Analytics.py` | Category breakdown, period summaries, monthly trend charts. |
| `pages/5_Reports.py` | Period picker, on-screen report, CSV download. |

Every page begins with `require_auth()` from `ui_helpers/session.py`.

## 10. Demonstration dataset

Created by `scripts/seed_demo.py` through the **services** (so all rules apply). Deterministic (no unseeded randomness), idempotent (rebuilds `data/demo.db`), fictional only.

- Users: `demo_ayesha` (`ayesha@example.test`) and `demo_bilal` (`bilal@example.test`); the shared demo password is printed by the script and documented in the README, clearly labelled **FICTIONAL / DEMO ONLY**.
- At least 4 consecutive months ending November 2026 (plus a few early-December entries dated on or before 2026-12-08), 40+ transactions per user, 8+ expense categories used per user, monthly salary income plus some irregular income.
- Budgets: for each user, an overall monthly budget with a savings target, plus category budgets whose statuses cover at least one each of `OK`, `WARNING` and `EXCEEDED` across the two users, and at least one weekly budget.

## 11. Test strategy

Isolated test data only (temp DB per test, test-only env). Marks: `unit`, `integration`. Coverage gate 80% on `finance/`.

**Unit**
- Amounts: normal, zero, negative, > 2 dp, maximum, non-numeric, NaN (BR-01).
- Dates and periods: boundaries, leap day, Monday start, custom `start > end` (BR-02, BR-07).
- Totals: empty, normal, income-only, expense-only, negative net (BR-08).
- Budget utilization: below, exactly at, above budget; zero allocation; 79.99 / 80 / 99.99 / 100 / 100.01 % (BR-10).
- Category aggregation, date-range filtering, net balance (BR-12).
- Password hashing and verification; JWT claims, expiry, signature, issuer, algorithm; missing / malformed / expired / invalid-signature tokens rejected.
- Account validation boundaries (BR-15).

**Integration**
- Register → login → JWT → protected workflow.
- Create a transaction → summary → persisted → retrieved → values verified.
- Create budget + transactions → warnings and reports reflect persisted data; edit/delete transaction → status changes.
- Authorization: User A cannot retrieve, update, delete or export User B's transactions or budgets, and cannot reference B's categories.
- Failed multi-step operation (e.g. registration whose default-category creation fails) leaves no partial rows.
- Demo dataset: seed into a temp DB and assert expected counts, totals and warning statuses.

## 12. CI and Git

- GitHub Actions (`.github/workflows/ci.yml`) runs on every push and pull request: install → `ruff` → `pytest` with coverage; uploads test results.
- JWT secret in CI is a **test-only** value from repository secret `TEST_JWT_SECRET` (a clearly labelled fallback exists in the workflow).
- Evidence required: one green run on `main`, one deliberately failing run on a throw-away branch/PR. See `docs/GIT_WORKFLOW.md`.

## 13. Assumptions and decisions

- Single local calendar and time zone: all dates are plain local calendar dates; no time-of-day on transactions. JWT `iat`/`exp` are UTC epoch seconds.
- One display currency (`CURRENCY`, default PKR); no conversion.
- Tokens are stateless: logout clears the browser session only; a stolen token stays valid until expiry (acceptable for a local app, documented).
- No login rate limiting (documented limitation; stretch only).
- Single role `user`; roles are reserved for future use. Authorization = authentication + ownership.
- Account deletion and password reset are out of scope.
