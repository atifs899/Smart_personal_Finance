# Hackathon rules and submission checklist

Source: SZABIST University Larkana, Department of Computer Science — Hackathon Fall 2026 brief.

## Rules from the brief
- Work on **one** of the given problems; develop an optimal solution; **complete on time**.
- Team size: **maximum 3 members**.
- Organizers may add requirements during the hackathon — re-check announcements before submitting.
- Confirm with the organizers that AI-assisted coding is allowed, and be ready to say how it was used.

## Submission items
- [ ] **Zip or Rar** containing the source code (`python scripts/make_submission_zip.py`)
- [ ] **Public GitHub repository link** (open it in a private window to confirm it is public)
- [ ] **5–6 slide presentation** explaining the approach (outline in `docs/SLIDES_OUTLINE.md`)
- [ ] Any extra requirement announced by the organizers

## What the jury scores — and what covers it
| Criterion | Our evidence |
|---|---|
| Presentation | 5–6 slides, rehearsed demo, 5-minute story: problem → architecture → rules → tests/CI → live demo |
| Software Engineering principles | Layered architecture, separation of concerns, repository pattern, pure domain logic, requirement traceability, CI, meaningful Git history |
| Live modifications | `docs/LIVE_MODIFICATION_GUIDE.md`; every member has practised changing a rule + its test |
| Technical understanding | Each member can explain any layer; phase summaries have "explain it to the jury" notes |

## Brief requirements → where they live
- [ ] Demo dataset for ≥ 2 users, multiple months, several expense categories (`scripts/seed_demo.py`)
- [ ] Users can enter, edit and delete their own data (Streamlit pages)
- [ ] Tests use isolated data and never touch the demo DB
- [ ] Fictional data only; no real bank data or credentials
- [ ] Password hashing, JWT with documented claims, expiry/signature validation
- [ ] Ownership checks in services and queries; no cross-user leaks (dashboards, queries, exports, errors)
- [ ] Traceability matrix (requirement → design → module → test): `docs/TRACEABILITY.md`
- [ ] Clean-environment run instructions: `README.md`
- [ ] GitHub Actions on push and PR; **green run evidence + deliberately failing run evidence**
- [ ] CI JWT secret is test-only, supplied through CI config

## Final 60 minutes
- [ ] Fresh clone into a new folder → follow the README exactly → app runs and tests pass
- [ ] Seed the demo DB; log in as both demo users; click every page
- [ ] CI is green on `main`; screenshots of green and red runs saved
- [ ] No `.env`, `.db` (except freshly seeded demo DB in the zip), secrets or caches in the repo
- [ ] Slides exported to PDF as backup; laptop charged; demo works offline
- [ ] Team roles for the Q&A agreed (who explains auth, data/DB, UI/analytics)

## Team roles (suggested, max 3)
| Member | Owns | Explains to the jury |
|---|---|---|
| 1 | Auth, JWT, security tests | FR-01, FR-02, NFR-08 |
| 2 | Database, repositories, transactions, budgets, calculations | FR-03…FR-07, NFR-05 |
| 3 | Streamlit UI, analytics, reports, CI, slides | FR-08, FR-10, FR-11, NFR-01, CI |
