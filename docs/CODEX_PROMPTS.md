# Codex prompts — Smart Personal Finance System

Paste these into Codex one at a time. Codex reads `AGENTS.md` automatically; every prompt also tells it to.

## How to run this

**Use the interactive Codex (CLI or IDE extension) for phases marked `[PLAN-GATE]`** so you can read the plan and reply `APPROVED`. In cloud-task mode, run the gated phase as two tasks: first "PLAN ONLY — change no files", then the implementation task with the approved plan pasted in.

Plus plans have usage limits, so keep every task to **one phase**. Don't ask Codex to "build everything".

**Your loop for every phase**
1. `git switch main && git pull && git switch -c phase/<N>-<slug>`
2. Paste the phase prompt. If it has a plan gate: read the plan, fix anything wrong, reply `APPROVED`.
3. Read the phase summary Codex produces (`docs/phases/PHASE-<N>-SUMMARY.md`).
4. **Read every `REVIEW-REQUIRED` item yourself** and run `ruff check . && ruff format --check . && pytest -q` locally.
5. Push → open PR → wait for green CI → merge → tag `phase-<N>-done`.
6. Next phase. Don't skip the review: the jury asks you to explain and modify this code live.

**Phases:** 0 Bootstrap · 1 Data layer `[GATE]` · 2 Auth & security `[GATE]` · 3 Categories & transactions · 4 Budgets & calculations `[GATE]` · 5 Analytics & reports · 6 Streamlit UI · 7 Demo data & hardening · 8 Final docs & audit · 9 Recurring (optional)

---

## PROMPT 0 — Kickoff (paste once, at the start of the first Codex session)

````text
You are the lead implementer of a hackathon project: the "Smart Personal Finance and Expense Management System" (Python, Streamlit, SQLite, JWT).

Before doing anything:
1. Read AGENTS.md completely. It defines your rules (security, architecture, testing, Git, phase protocol). Follow it strictly.
2. Read docs/PRD.md completely. It is the single source of truth for requirements, business rules (BR-xx), data model and acceptance criteria.
3. Read docs/GIT_WORKFLOW.md, docs/HACKATHON_CHECKLIST.md, docs/TRACEABILITY.md and docs/CODEX_PROMPTS.md (the summary template at the bottom).

How we will work:
- We build in phases 0-8 (phase 9 is optional). I will give you one phase per task. Do only that phase.
- Phases marked [PLAN-GATE]: reply with a plan only and wait for my "APPROVED" before writing code.
- Every phase ends with: ruff + pytest passing, docs/TRACEABILITY.md updated, docs/phases/PHASE-<N>-SUMMARY.md written from the template, commits on the phase branch, and the same summary repeated in your reply.
- Flag anything I must review personally as REVIEW-REQUIRED (security code, money math, ownership filters, assumptions).
- The jury grades software-engineering principles, live modifications and technical understanding. Keep code simple, explicit and explainable by a student. No clever abstractions.
- If anything is ambiguous, or you want to deviate from the PRD, stop and ask.

Do not write any code now. Reply only with:
(a) a 6-8 line summary of the project in your own words,
(b) the list of out-of-scope items,
(c) any ambiguity or contradiction you found in AGENTS.md or the PRD, or "none".
Then wait for the Phase 0 prompt.
````

---

## PHASE 0 — Bootstrap (branch `phase/0-bootstrap`)

````text
PHASE 0 — Project bootstrap. Branch: phase/0-bootstrap (create it from main).
Read AGENTS.md and docs/PRD.md first (sections 3, 12, 13).

SCOPE
1. Create the folder skeleton from AGENTS.md section 3 (with __init__.py where needed). Keep data/ with a .gitkeep.
2. requirements.txt: streamlit, PyJWT, bcrypt, pandas — use compatible version ranges (>=,<), no exact pins needed.
   requirements-dev.txt: "-r requirements.txt", pytest, pytest-cov, ruff.
3. pyproject.toml:
   - ruff: line-length 100, target py311, lint select E,F,I,B,UP,SIM; formatter defaults.
   - pytest: testpaths=["tests"], markers unit/integration (strict markers), addopts "-ra".
   - coverage: source=["finance"]; do NOT set fail_under yet (Phase 7 adds it).
4. finance/config.py: frozen dataclass Settings + load_settings(env=os.environ). Variables and rules exactly as PRD section 3 (JWT_SECRET required and >= 32 chars; JWT_TTL_MINUTES 1-1440 default 60; FINANCE_DB_PATH default data/finance.db; BCRYPT_ROUNDS 4-15 default 12; CURRENCY default PKR). Invalid values raise ConfigError with a clear message that never prints the secret.
5. finance/errors.py: AppError base; ValidationError (optional field name), AuthenticationError, NotFoundError, ConflictError, ConfigError.
6. finance/clock.py: today() and now_utc() — the single source of time (AGENTS.md R10).
7. tests/conftest.py: fixtures — settings (test-only JWT_SECRET of 32+ chars, BCRYPT_ROUNDS=4), tmp_db_path (under tmp_path). Make sure no test can fall back to data/demo.db or data/finance.db.
8. Tests (unit): config defaults; missing secret; short secret; TTL and rounds out of range; error hierarchy; clock returns date / aware UTC datetime.
9. README.md skeleton: what the project is, tech stack, setup (venv, install, copy .env.example to .env), how to run tests; mark "to be completed in Phase 8".
10. Run the exact commands from .github/workflows/ci.yml locally (ruff check, ruff format --check, pytest with coverage). Do NOT edit the workflow; if it cannot work, report why.

OUT OF SCOPE: database, auth, services, UI.

ACCEPTANCE: `ruff check . && ruff format --check . && pytest -q` passes; `python -c "import finance"` works; no secrets or .env committed.

CLOSE-OUT: update docs/TRACEABILITY.md (NFR-02, NFR-07 rows); write docs/phases/PHASE-0-SUMMARY.md from the template in docs/CODEX_PROMPTS.md; commit on phase/0-bootstrap (do not push, do not merge); repeat the summary in your reply; STOP.
````

---

## PHASE 1 — Data layer `[PLAN-GATE]` (branch `phase/1-data-layer`)

````text
PHASE 1 — Data layer: schema, connection, models, pure domain helpers, repositories. Branch: phase/1-data-layer.
Read AGENTS.md, docs/PRD.md (sections 3, 4, 5: BR-01, BR-02, BR-06, BR-07) and docs/phases/PHASE-0-SUMMARY.md first.

[PLAN-GATE] Step 1 — reply with a PLAN ONLY and stop. Do not create or edit files until I reply "APPROVED". The plan must list:
- the final DDL (should match PRD section 4; point out any change you propose and why);
- every module with its public function signatures (db/connection.py, db/init_db.py, models, domain/money.py, domain/periods.py, the four repositories);
- how connection and transaction handling works (foreign_keys ON, row_factory, a commit-or-rollback context manager);
- the exact test list per file, including boundary and ownership tests;
- risks or ambiguities.

Step 2 (after APPROVED) — implement:
1. db/schema.sql, db/connection.py (get_connection(path), transaction() context manager), db/init_db.py (idempotent init_db(path)).
2. models/: dataclasses User, Category, Transaction, Budget; enums TxnType (INCOME/EXPENSE), PeriodType (WEEKLY/MONTHLY).
3. domain/money.py: parse_amount(value) -> Decimal (BR-01), to_minor(), from_minor(), format_money(amount, currency).
4. domain/periods.py: Period(start, end) dataclass; day_period, week_period (Monday-Sunday), month_period, custom_period (start <= end), budget_period_start(period_type, date); date parsing/validation per BR-02.
5. repositories (user_repo, category_repo, transaction_repo, budget_repo): create/get/list/update/delete plus aggregate queries (sum by type in a period, sum by category in a period, sums by month). EVERY user-owned method takes user_id and filters by it. Repositories return model objects or minor-unit ints and contain no business rules.
6. Do not build services yet.

TESTS (unit + integration, temp DB only)
- Schema: all tables and indexes exist; foreign_keys is ON; CHECK rejects amount_minor <= 0; composite FK rejects a transaction or budget that references another user's category; RESTRICT blocks deleting a category that has transactions; unique indexes (user+name; overall budget uniqueness via COALESCE index; category budget uniqueness); savings target on a category budget rejected.
- Money: 0, -0.01, 0.01, 0.001, 1, "12.50", 999999999.99, 1000000000.00, "abc", None, True, NaN, inf, float 0.1 (via str); to_minor/from_minor round trip.
- Periods: month boundaries, leap-year February, week starts Monday, year rollover, single day, custom start > end invalid, date before 2000-01-01, bad formats.
- Repositories: User B cannot get / update / delete / list User A's rows (returns None / 0 rows / empty); aggregates return only the requesting user's sums.

CLOSE-OUT: ruff + pytest pass; update docs/TRACEABILITY.md (FR-03, FR-04, NFR-04, NFR-05, NFR-08, BR-01, BR-02, BR-06, BR-07 rows); write docs/phases/PHASE-1-SUMMARY.md from the template (REVIEW-REQUIRED: schema constraints, ownership filters in every repository, money conversion); commit on phase/1-data-layer (no push, no merge); repeat the summary; STOP.
````

---

## PHASE 2 — Authentication and security `[PLAN-GATE]` (branch `phase/2-auth-security`)

````text
PHASE 2 — Passwords, JWT, authorization context, auth service. Branch: phase/2-auth-security.
Read AGENTS.md (R1, R3, R4, R6, R7, R8, T4), docs/PRD.md (BR-05, BR-15, BR-16, sections 6 FR-01/FR-02 and 8) and the Phase 0-1 summaries first.

[PLAN-GATE] Step 1 — PLAN ONLY, then stop until I reply "APPROVED". Include: module list with signatures (security/passwords.py, security/jwt_tokens.py, security/authorization.py, services/auth_service.py), the exact JWT claims and decode options, the registration flow (validation order, atomic user + default categories), the login flow (including the dummy-hash step for unknown users), how AuthContext reaches other services, the full test list, and risks.

Step 2 (after APPROVED) — implement:
1. security/passwords.py: hash_password, verify_password (bcrypt, cost from settings, >72-byte passwords rejected before hashing).
2. security/jwt_tokens.py: issue_token(user_id, settings, now) and verify_token(token, settings, now) exactly per PRD section 8 (HS256, algorithms pinned, required claims, issuer check, no leeway, jti). Time is injected.
3. security/authorization.py: AuthContext(user_id, issued_at, expires_at); helper to build it from a verified token.
4. services/auth_service.py: register(conn, settings, username, email, password) — validates per BR-15, creates user + default categories (BR-05) in ONE DB transaction; login(conn, settings, username, password) -> (token, user) with one generic error for wrong password and unknown user; authenticate(conn, settings, token) -> AuthContext (also verifies the user still exists).
5. Never log or return password hashes. Error messages must not reveal whether a username exists.

TESTS
- Passwords: hash != plaintext; starts with "$2"; verify correct / wrong / empty; two hashes of one password differ; 72-byte limit boundary (72 ok, 73 rejected).
- JWT: all claims present (sub, iat, exp, iss, jti); exp == iat + TTL; expired token rejected (inject time); invalid signature; tampered payload; malformed ("", "abc", "a.b.c"); missing (None); alg "none"; wrong issuer; missing exp/sub/jti; non-integer sub; token for a deleted user rejected by authenticate.
- Registration: valid; username length 2/3/30/31; invalid characters; email invalid forms; password 7/8 chars, no digit, no letter; duplicates in different letter case; default categories created; rollback test — force the default-category step to fail and assert no user row remains.
- Login: success returns a verifiable token; wrong password and unknown user give identical message and exception type.
- Integration: register -> login -> token -> authenticate -> call a protected service function (list categories) with the resulting AuthContext; same call with a tampered or expired token is rejected.

CLOSE-OUT: ruff + pytest pass; update TRACEABILITY (FR-01, FR-02, NFR-08, BR-05, BR-15, BR-16); write PHASE-2-SUMMARY.md (REVIEW-REQUIRED: everything in finance/security/, the registration transaction, error messages); commit on phase/2-auth-security (no push, no merge); repeat the summary; STOP.
````

---

## PHASE 3 — Categories and transactions (branch `phase/3-categories-transactions`)

````text
PHASE 3 — Category and transaction services. Branch: phase/3-categories-transactions.
Read AGENTS.md, docs/PRD.md (BR-01..BR-06, FR-03, FR-04) and the previous phase summaries first.

SCOPE
1. services/category_service.py: create, list, get, rename, delete (BR-04). Every function takes ctx: AuthContext first and works only on ctx.user_id's data.
2. services/transaction_service.py: create, get, list (filters: date range, type, category; sorted date desc then id desc), update, delete. Validate amount (BR-01), date (BR-02, not in the future, "today" injected), type/category match (BR-03), description <= 200 chars. A foreign or missing category or transaction -> NotFoundError with identical wording.
3. Updates are all-or-nothing: a rejected update leaves the row unchanged.
4. No UI work.

TESTS
- Categories (unit): name length 0/1/40/41; whitespace trimming; duplicate in another letter case; delete blocked when used by a transaction (ConflictError); kind change blocked when in use; rename ok.
- Transactions (unit): amount boundaries (0, -1, 0.01, 0.001, max, max+0.01); date today ok / tomorrow rejected / 1999-12-31 rejected / invalid string; type vs category kind mismatch; description 200 vs 201 chars.
- Integration: create -> persisted -> retrieved -> values equal; update changes values and updated_at; delete removes; list filters and ordering.
- Authorization: User A cannot get / update / delete User B's transaction, cannot create or update a transaction using B's category, cannot list B's data; every failure is NotFoundError with the same message as a nonexistent id; a rejected cross-user update leaves B's row unchanged.

CLOSE-OUT: ruff + pytest pass; update TRACEABILITY (FR-03, FR-04, BR-01..BR-04, BR-06); write PHASE-3-SUMMARY.md (REVIEW-REQUIRED: ownership checks, error wording, date rules); commit on phase/3-categories-transactions (no push, no merge); repeat the summary; STOP.
````

---

## PHASE 4 — Budgets and financial calculations `[PLAN-GATE]` (branch `phase/4-budgets-calculations`)

````text
PHASE 4 — Summaries, budgets, utilization and warnings. Branch: phase/4-budgets-calculations.
Read AGENTS.md, docs/PRD.md (BR-07..BR-11, FR-05, FR-06, FR-07) and the previous phase summaries first.

[PLAN-GATE] Step 1 — PLAN ONLY, then wait for "APPROVED". Include: signatures for domain/summary_calc.py, domain/budget_calc.py, services/summary_service.py, services/budget_service.py; the exact status algorithm (exact Decimal comparison, thresholds as named constants); rounding approach (HALF_UP for display only); how weekly/monthly normalization works; the test list with the concrete numbers you will use for 79.99 / 80 / 99.99 / 100 / 100.01 %; risks.

Step 2 (after APPROVED) — implement:
1. domain/summary_calc.py (pure): build a Summary (total_income, total_expense, net_balance, savings, savings_rate) from totals (BR-08).
2. domain/budget_calc.py (pure): evaluate_budget(allocated, spent) -> utilization_pct, remaining, status (OK/WARNING/REACHED/EXCEEDED) per BR-10 including the defensive zero-allocation case; savings_progress(savings, target) per BR-11.
3. services/summary_service.py: get_summary(ctx, period) for day / month / custom periods, derived from persisted data only.
4. services/budget_service.py: create / update / delete / list budgets (BR-09: normalized period start, owned EXPENSE category only, unique scope -> ConflictError, allocated > 0, savings target only on overall budgets) and get_budget_status(ctx, period_type, date) returning each budget's spent, utilization, remaining, status, savings progress, plus a list of warnings.

TESTS
- Summary (unit): empty dataset; income only; expense only; normal; negative net (savings = 0); savings_rate None when income = 0; inclusive period ends (first and last day).
- Budget calc (unit): below, exactly at 80%, 99.99%, exactly 100% (REACHED), 100.01% (EXCEEDED); zero allocation with and without spend; rounding HALF_UP edge (e.g. 12.345%); remaining negative; status uses exact values, not rounded ones (e.g. 99.999% is WARNING, not REACHED).
- Budget service (unit): weekly date normalizes to Monday, monthly to day 1; duplicate scope; INCOME category rejected; foreign category rejected; target on category budget rejected; allocated 0 / negative rejected.
- Integration: create budget + transactions -> status and warnings match persisted data; edit a transaction -> status changes; delete a transaction -> status changes; overall budget savings progress.
- Authorization: User A cannot read, update or delete User B's budgets or summaries; B's expenses never count toward A's budget.

CLOSE-OUT: ruff + pytest pass; update TRACEABILITY (FR-05, FR-06, FR-07, BR-07..BR-11); write PHASE-4-SUMMARY.md (REVIEW-REQUIRED: all money math and status thresholds, period boundaries, ownership filters in aggregate queries); commit on phase/4-budgets-calculations (no push, no merge); repeat the summary; STOP.
````

---

## PHASE 5 — Analytics and reports (branch `phase/5-analytics-reports`)

````text
PHASE 5 — Spending analytics, report, CSV export. Branch: phase/5-analytics-reports.
Read AGENTS.md, docs/PRD.md (BR-12, BR-13, FR-08, FR-11) and the previous phase summaries first.

SCOPE
1. services/analytics_service.py: category_breakdown(ctx, period) (amount and % share per EXPENSE category); period_summaries(ctx, period, granularity WEEK|MONTH); monthly_trend(ctx, end_month, months=6) with zero-filled months; top_expense_categories(ctx, period, n=5). Pure aggregation logic goes in domain/ and stays unit-testable.
2. services/report_service.py: export_transactions_csv(ctx, period) -> str (header row, only the authenticated user's rows, CSV formula-injection protection per BR-13, correct quoting of commas / quotes / newlines); build_report(ctx, period) -> Report dataclass and render_report_markdown(report). Report totals must come from summary_service so numbers are consistent.

TESTS
- Analytics (unit + integration) with a small hand-computed dataset: breakdown amounts and shares; shares sum to 100% within rounding; empty period; single category; trend includes zero months and spans a year boundary; period summaries per week and per month.
- Export: header present; only own rows; User A's export never contains User B's descriptions or amounts; cells beginning with = + - @ are prefixed with '; commas, quotes and newlines are quoted correctly; invalid or missing context rejected.
- Report: totals equal get_summary for the same period; empty period renders without error.

CLOSE-OUT: ruff + pytest pass; update TRACEABILITY (FR-08, FR-11, BR-12, BR-13, NFR-08); write PHASE-5-SUMMARY.md (REVIEW-REQUIRED: export scoping and CSV escaping, rounding of percentages); commit on phase/5-analytics-reports (no push, no merge); repeat the summary; STOP.
````

---

## PHASE 6 — Streamlit UI (branch `phase/6-streamlit-ui`)

````text
PHASE 6 — Streamlit presentation layer. Branch: phase/6-streamlit-ui.
Read AGENTS.md, docs/PRD.md (section 9, FR-10, NFR-01) and the previous phase summaries first.

SCOPE
1. ui_helpers/session.py: store the JWT in st.session_state only; require_auth() validates the token via auth_service.authenticate on EVERY rerun, returns the AuthContext, and on missing/invalid/expired token clears the session, shows a login prompt and calls st.stop(). Also helpers for a DB connection per run and for settings.
2. ui_helpers/formatting.py: money, date and percentage formatting (currency from settings).
3. app.py (Login and Register tabs; logout button), pages/1_Dashboard.py, 2_Transactions.py (including category management), 3_Budgets.py, 4_Analytics.py, 5_Reports.py — exactly as PRD section 9.
4. Rules: pages call services only (no SQL, no sqlite3, no repositories, no business rules, no ownership checks). Catch AppError subclasses and show friendly messages with st.error; never show stack traces. Use st.form for inputs, confirmation before delete, default period = current month, st.bar_chart / st.line_chart for charts, a download button for CSV.
5. .streamlit/config.toml with browser.gatherUsageStats = false. No secrets in it.

TESTS
- Unit: formatting helpers (rounding, negative amounts, currency label).
- UI smoke with streamlit.testing.v1.AppTest, using a temp DB and test env: app.py loads without exception; a page opened without a token shows the login prompt and renders no financial data; register + login through the UI sets the session; an expired token (injected time) is rejected on the next rerun; logout clears the session.
- Add a short MANUAL UI TEST CHECKLIST to the phase summary (steps I must click through myself).

CLOSE-OUT: ruff + pytest pass; update TRACEABILITY (FR-10, NFR-01, NFR-02); write PHASE-6-SUMMARY.md (REVIEW-REQUIRED: session handling and require_auth, that no page contains business logic); commit on phase/6-streamlit-ui (no push, no merge); repeat the summary; STOP.
````

---

## PHASE 7 — Demo dataset and hardening (branch `phase/7-demo-hardening`)

````text
PHASE 7 — Demonstration data, end-to-end tests, coverage gate. Branch: phase/7-demo-hardening.
Read AGENTS.md, docs/PRD.md (section 10, section 11) and the previous phase summaries first.

SCOPE
1. scripts/seed_demo.py: rebuilds data/demo.db using the SERVICES (so all rules apply). Deterministic, idempotent. Two fictional users (demo_ayesha, demo_bilal), 4+ consecutive months ending November 2026 plus a few early-December entries dated on or before 2026-12-08, 40+ transactions per user, 8+ expense categories each, budgets with a savings target and a spread of OK / WARNING / EXCEEDED statuses, at least one weekly budget. Print the demo credentials clearly labelled FICTIONAL / DEMO ONLY. Document the expected totals in the script docstring.
2. tests/integration/test_demo_dataset.py: seed into a temp path and assert counts, per-user totals (expected numbers computed independently from the seed table, not via the services), budget statuses, and that user A's data never appears in user B's summaries or exports.
3. tests/integration/test_end_to_end.py: register two users -> login -> transactions -> budgets -> summary -> analytics -> report/CSV -> cross-user denial -> token expiry -> rollback on a forced failure.
4. Prove tests are isolated: a test or conftest guard that fails if any test opens data/demo.db or data/finance.db.
5. Coverage: run pytest --cov=finance --cov-report=term-missing; add tests for important uncovered branches; then set fail_under = 80 in pyproject.toml's coverage config (CI picks it up without workflow changes).

CLOSE-OUT: ruff + pytest pass with the coverage gate; update TRACEABILITY; write PHASE-7-SUMMARY.md (include the coverage table; REVIEW-REQUIRED: seed data realism and golden numbers); commit on phase/7-demo-hardening (no push, no merge); repeat the summary; STOP.
````

---

## PHASE 8 — Final docs and audit (branch `phase/8-final-docs-audit`)

````text
PHASE 8 — Final documentation, submission tooling, audit. Branch: phase/8-final-docs-audit.
Read everything in AGENTS.md, docs/ and all phase summaries first.

SCOPE
1. README.md (NFR-06): project description, features, architecture overview (a Mermaid diagram), prerequisites, clone -> venv -> install -> .env -> init/seed -> run Streamlit -> run tests, with commands for Windows (PowerShell), macOS and Linux; demo credentials (FICTIONAL / DEMO ONLY); project structure; CI badge and placeholders for the green-run and failing-run URLs; limitations from PRD section 13; troubleshooting.
2. docs/TRACEABILITY.md: replace every placeholder with real, existing test names; mark each row Done or explain the gap. Verify each referenced test exists.
3. docs/SLIDES_OUTLINE.md: a 6-slide outline (problem and scope; architecture; data model and key business rules; security and testing/CI with real numbers from this repo; live demo script; team, AI-assisted workflow and lessons), using actual facts from the repo.
4. docs/LIVE_MODIFICATION_GUIDE.md: for at least 10 likely live-modification requests (e.g. change the warning threshold to 90%, add a yearly budget period, add a "notes" field to transactions, add a new default category, change the JWT lifetime, add a Weekly summary card) give: files to change, the rule/test to update, and the command to verify.
5. scripts/make_submission_zip.py: builds dist/submission.zip with source, docs, tests, README, a freshly seeded data/demo.db; excludes .git, virtualenvs, caches, .env, other *.db. Add a test for the exclusion logic.
6. FINAL AUDIT, written into PHASE-8-SUMMARY.md: simulate a clean environment (new venv, install, run tests, run the seed script, import the app); scan the repo for secrets and committed .env/.db files; check AGENTS.md layering rules by searching for forbidden imports (sqlite3 in pages/services, SQL outside repositories); verify every FR/NFR in the PRD against the code and list gaps honestly.

CLOSE-OUT: ruff + pytest pass; commit on phase/8-final-docs-audit (no push, no merge); repeat the summary; STOP.
````

---

## PHASE 9 — Recurring transactions (optional, branch `phase/9-recurring`)

````text
PHASE 9 (OPTIONAL — only if Phases 0-8 are merged and green) — Recurring transactions (FR-09, BR-14). Branch: phase/9-recurring.
Read AGENTS.md, docs/PRD.md (BR-14, section 4 optional table) and all phase summaries first.

[PLAN-GATE] PLAN ONLY first: schema addition, service signatures, the documented occurrence rules (including month-end handling), test list. Wait for "APPROVED".

SCOPE after approval: recurring_rules table (with the composite FK), repository, services/recurring_service.py (create / list / update / delete rules; expected_occurrences(ctx, until_date); explicit user-triggered generation of real transactions, idempotent so one occurrence is never created twice), a small section in the Transactions page.
TESTS: weekly and monthly sequences; month-end rule (31st -> last day); end_date respected; leap year; generation is idempotent; ownership isolation; generated transactions pass all BR-01..BR-03 rules.
CLOSE-OUT: as in earlier phases; update TRACEABILITY (FR-09, BR-14); write PHASE-9-SUMMARY.md; commit; STOP.
````

---

## Phase summary template

Codex writes this to `docs/phases/PHASE-<N>-SUMMARY.md` and repeats it in its reply.

````markdown
# Phase <N> summary — <title>

**Branch:** phase/<N>-<slug> · **Commits:** <count and short list>

## What was built
<5–10 lines, plain language>

## Files added / changed
<list with one-line purpose each>

## Requirements covered
<FR / NFR / BR ids>

## Tests
| File | Tests added | Covers |
|---|---|---|
<rows>
**Commands run and result:** `ruff check .` · `ruff format --check .` · `pytest -q` → <paste actual output summary: passed/failed counts>
**Coverage (if run):** <total % and lowest modules>

## Decisions and assumptions
<anything chosen that the PRD did not dictate>

## Deviations from the PRD or AGENTS.md
<none, or list with reason>

## REVIEW-REQUIRED (human must read these)
- <file:line or function> — <why it needs a human>

## Known gaps / follow-ups
<honest list; "none" if none>

## Explain it to the jury (3–5 bullets)
- <how this phase works in plain words, and where to change it live>

## Ready for next phase?
<yes/no and why>
````

---

## Utility prompts

**Review only (no changes) — run before merging any phase**

````text
REVIEW ONLY. Do not modify any file. Review the diff of this branch against main using AGENTS.md and docs/PRD.md. Report: (1) violations of AGENTS.md rules R1-R11 / T1-T8 / G1-G5 with file:line, (2) missing boundary or security tests, (3) any place a query or service could expose another user's data, (4) requirements in this phase's scope that are not implemented, (5) code that would be hard to explain in a live demo. Sort by severity.
````

**Fix a CI failure**

````text
CI is failing on this branch. Here is the log:
<paste the failing step output>
Find the root cause. Do not weaken, delete or skip any test and do not edit .github/workflows/. Fix the code (or the test, only if the test itself is wrong — say why), rerun ruff and pytest locally, and report what failed, why, and what you changed.
````

**Resume after an interruption or usage limit**

````text
Resume. Read AGENTS.md, docs/PRD.md and the latest docs/phases/PHASE-*-SUMMARY.md. We were working on Phase <N> on branch phase/<N>-<slug>. Run git status, git log --oneline -10 and the test suite to see where we are. Report what is done and what is missing from the Phase <N> scope, then finish only the missing parts. Same close-out rules apply.
````
