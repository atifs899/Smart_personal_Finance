# AGENTS.md — Operating rules for AI coding agents

> Read this file completely before every task, then read `docs/PRD.md`.
> Priority if instructions conflict: (1) the human's current prompt → (2) this file → (3) `docs/PRD.md` → (4) your own judgment.
> If a requirement is ambiguous or missing, STOP and ask. Do not guess.

## 1. Project

**Smart Personal Finance and Expense Management System** — SZABIST Larkana CS Hackathon (Fall 2026).
A local, multi-user app: Streamlit UI + Python services + SQLite. Runs fully offline. Fictional data only.

The jury grades: presentation, software-engineering principles, live modifications, technical understanding.
So the code must be **simple, readable and explainable by a student in a live demo**. Prefer boring and clear over clever.

## 2. Tech stack (fixed — do not change without approval)

| Concern | Choice |
|---|---|
| Language | Python 3.11+ |
| UI | Streamlit (presentation only) |
| Database | SQLite via stdlib `sqlite3`, parameterized queries only |
| Auth | `PyJWT` (HS256) + `bcrypt` |
| Charts | Streamlit built-in charts (`pandas` only for chart data) |
| Tests | `pytest`, `pytest-cov` |
| Lint/format | `ruff` |

Forbidden: ORMs, FastAPI/Flask, Docker, cloud services, any network call or third-party API, new dependencies without approval.

## 3. Project layout and dependency direction

```
app.py                  Streamlit entry: login / register / logout
pages/                  Streamlit pages (presentation only)
finance/
  config.py             env-based settings
  clock.py              today() / now_utc() helpers (injectable for tests)
  errors.py             domain exceptions
  domain/               PURE logic: money, periods, summary + budget calculations (no DB, no Streamlit)
  models/               dataclasses + enums
  db/                   connection, schema.sql, init
  repositories/         the ONLY place SQL lives; every user-owned query filters by user_id
  security/             password hashing, JWT, AuthContext
  services/             auth, category, transaction, budget, summary, analytics, report
  ui_helpers/           session handling, formatting (no business rules)
scripts/                seed_demo.py, make_submission_zip.py
tests/unit/  tests/integration/  tests/conftest.py
docs/                   PRD, traceability, phase summaries, checklists
```

Direction: `pages → services → (domain, repositories) → db`. Never skip or reverse a layer.
Pages never import `sqlite3` or repositories. Repositories contain no business rules. `domain/` has no I/O.

## 4. Hard rules (security and correctness)

- **R1 Secrets.** Never hardcode or commit secrets. `JWT_SECRET` comes from the environment; the app refuses to start if it is missing or shorter than 32 characters. Never log passwords, hashes or tokens.
- **R2 SQL.** Parameterized queries only. No f-string / `.format` / `%` SQL.
- **R3 Ownership.** Every repository method touching user-owned data takes `user_id` and filters by it. Another user's record behaves exactly like a missing record (`NotFoundError`). Cross-user references are blocked in the DB (composite FKs) and in services.
- **R4 Authorization in services.** Every service function except `register`/`login` takes `ctx: AuthContext` as its first argument, built from a validated JWT. The UI never "checks ownership" itself.
- **R5 Money.** `Decimal` in Python, integer minor units (×100) in the DB. Never `float`.
- **R6 Passwords.** bcrypt only. Plaintext is never stored or logged. Login failures use one generic message.
- **R7 JWT.** HS256, `algorithms` pinned on decode, required claims enforced (PRD §8).
- **R8 Errors.** Raise the domain exceptions in `finance/errors.py`. The UI converts them to friendly messages. Never show stack traces, SQL, or another user's data.
- **R9 Atomicity.** Multi-statement writes run in one DB transaction (commit or full rollback).
- **R10 Time.** Anything that needs "today"/"now" accepts it as a parameter (default from `finance/clock.py`) so tests are deterministic.
- **R11 No hidden state.** No module-level DB connections or caches. Inject connections.

## 5. Code quality

- Type hints on every public function; 1–2 line docstring on public functions/classes, citing the PRD id (e.g. `BR-10`, `FR-07`) where relevant.
- Functions ≤ ~40 lines, one job each. No dead code, no commented-out code.
- No `TODO` left behind unless listed in the phase summary.
- `ruff check .` and `ruff format --check .` must be clean.

## 6. Testing rules

- **T1** Every feature ships with tests in the same commit.
- **T2 Isolation.** Tests use fixtures and a temp DB (`tmp_path`). They never read or write `data/demo.db` or `data/finance.db`, and never touch the network.
- **T3 Boundaries are mandatory:** below / exactly-at / above, zero, negative, empty, maximum.
- **T4 Security tests are mandatory:** ownership (User A vs User B), expired / malformed / missing / tampered / wrong-algorithm tokens.
- **T5** Name tests `test_<unit>_<condition>_<expected>` and mark them `@pytest.mark.unit` or `@pytest.mark.integration`.
- **T6** Never delete, weaken, skip or `xfail` a test to get green. If a test is wrong, say so in the phase summary.
- **T7** Before declaring any task done, run `ruff check . && ruff format --check . && pytest -q` and paste the result in the phase summary.
- **T8** No `sleep`. Fake time with the injected clock.

## 7. Git rules

- **G1** Work only on the branch named in the prompt (`phase/<N>-<slug>`). Never commit to `main`, never force-push, never rewrite history.
- **G2** Conventional commits (`feat|fix|test|docs|chore|refactor|ci`), imperative, subject ≤ 72 chars. Small logical commits — code and its tests together.
- **G3** Never commit `.env`, `*.db`, virtualenvs or caches. Check `git status` before each commit.
- **G4** Do not push or open PRs unless the prompt says so.
- **G5** Do not edit `.github/workflows/`, `docs/PRD.md` or this file without approval. Propose the change in the phase summary instead.

## 8. Phase protocol

1. One phase per task. Do only that phase's scope.
2. A phase marked `[PLAN-GATE]`: reply first with a plan only (files, function signatures, rules, test list, risks) and STOP until the human replies `APPROVED`.
3. At the end: update `docs/TRACEABILITY.md`, write `docs/phases/PHASE-<N>-SUMMARY.md` using the template in `docs/CODEX_PROMPTS.md`, and repeat the summary in your reply.
4. Mark anything a human must personally review as `REVIEW-REQUIRED` (security code, money math, ownership filters, any assumption you made).

## 9. Stop and ask when

- a requirement is ambiguous or contradicts another;
- you need a new dependency;
- you must change the schema after the Phase 1 plan was approved;
- a test still fails after two fix attempts and the root cause is unclear;
- you would deviate from the PRD;
- the change touches CI config or secrets.

## 10. Out of scope (from the hackathon brief)

Cloud deployment, bank linking, payment gateways, third-party financial APIs, live exchange rates, AI/ML prediction, mobile/web apps beyond Streamlit, tax filing, investment advice, real financial data.

## 11. Definition of done (per phase)

- Phase scope fully implemented, nothing extra.
- New code covered by unit and/or integration tests; boundary and security tests present.
- `ruff check .`, `ruff format --check .` and `pytest -q` all pass locally.
- `docs/TRACEABILITY.md` updated; phase summary written; commits on the phase branch.
