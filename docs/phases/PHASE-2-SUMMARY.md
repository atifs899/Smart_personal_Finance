# Phase 2 summary — Authentication and authorization

**Branch** `phase/2-auth-security` from `09edc54`. Three local commits cover security helpers (`4fcd517`), account services and integration tests (`3aac6f1`), and phase evidence (`docs: record Phase 2 verification and traceability`).

## What was built

Registration validates username, email and password in order. It stores a salted bcrypt hash and twelve default categories in one SQLite transaction.
Login checks known credentials or runs a dummy bcrypt check for a missing account. Credential failures share one public message.
Successful login returns a signed HS256 token and an account record with five public fields.
Session verification checks the signature, issuer, required claims, subject, identifier and time boundaries, then verifies that the account still exists.
The first protected category operation filters by the user ID from the authenticated context.

## Files added / changed

| Files | Purpose |
|---|---|
| `finance/security/passwords.py` | UTF-8 password policy, hashing, verification and dummy check |
| `finance/security/jwt_tokens.py`, `authorization.py` | Issue/verify sessions and carry the verified identity into protected services |
| `finance/domain/accounts.py`, `finance/models/records.py` | Validate identities and define the public account record |
| `finance/db/errors.py` | Translate SQLite failures and expected account uniqueness conflicts to public errors |
| `finance/services/auth_service.py`, `category_service.py` | Registration, login, authentication and owner-scoped category listing |
| Five test files below | Boundary tests and isolated service workflows |
| `docs/TRACEABILITY.md`, this summary | Trace requirements to tests and record local verification |

## Requirements covered

BR-05, BR-15, BR-16 and FR-02 have implementation and test evidence. FR-01 covers registration and login in this phase. Its logout criterion belongs to the Phase 6 UI. NFR-08 now has protected category isolation and generic authentication error tests.

## Tests

| File | New cases | Covers |
|---|---:|---|
| `tests/unit/test_passwords.py` | 3 | Salt, bcrypt cost, correct/wrong/empty passwords and 72/73-byte boundaries |
| `tests/unit/test_jwt_tokens.py` | 28 | Claims, TTL, signature, algorithms, malformed tokens and exact expiry |
| `tests/unit/test_account_validation.py` | 26 | Username, email and password limits, invalid forms and validation order |
| `tests/integration/test_auth_service.py` | 6 | Registration, duplicate conflicts, twelve defaults, rollback, dummy bcrypt check and hash-free results |
| `tests/integration/test_protected_categories.py` | 3 | Two distinct owners, blocked category reads and a deleted account |

Verification on Windows with Python 3.14.10 from an activated project virtual environment:

```text
ruff check .                  All checks passed!
ruff format --check .         All files already formatted
pytest -q                     146 passed
pytest --cov=finance --cov-report=term-missing --cov-report=xml --junitxml=test-results.xml
                              146 passed, XML reports generated
```

Statement coverage was 98% (394/402). The lowest module was `passwords.py` at 88%, with the non-string and unencodable-string input paths uncovered. Both service modules had 100% statement coverage.

## Decisions and assumptions

The simple email pattern accepts ASCII addresses up to 254 characters and uses the schema's case-insensitive uniqueness constraint. The password length is measured in UTF-8 bytes. A generic registration conflict covers duplicate email and username.

## Deviations from the PRD or AGENTS.md

As approved, PyJWT verifies the signature, issuer and required claims with HS256 pinned. Its built-in `iat` and `exp` checks are disabled so the verifier can enforce both against the same injected instant with zero leeway. The valid interval is `iat <= now < exp`. The `authenticate` service constructs the context required by R4.

## REVIEW-REQUIRED

- Inspect every module in `finance/security/`, including the dummy bcrypt comparison, clock checks, verified subject range and context construction.
- Review the registration transaction and uniqueness translation. The forced category failure test verifies full rollback through a second connection.
- Review the public account fields, error wording and transfer of the verified user ID into the category lookup.

## Known gaps / follow-ups

Linux CI verification is pending. UI logout and Streamlit session storage belong to Phase 6. Per PRD §13, token revocation and login rate limiting are outside this phase.

## Explain it to the jury

- Follow a registration through its 13 inserts. A failure partway through the categories rolls back the entire account.
- Advance the injected clock to the expiry second. Authentication refuses the session before any category query.
- Sign in two users. Each sees twelve default categories with distinct owners and IDs.

## Ready for next phase?

Yes. Phase 2 passes local acceptance and is ready for human review.
