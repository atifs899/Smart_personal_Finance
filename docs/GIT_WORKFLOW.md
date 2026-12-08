# Git and GitHub workflow

The hackathon requires a **public GitHub repository**, meaningful Git history, and CI evidence. Follow this from the first commit.

## 1. One-time setup (human does this, not Codex)

1. Create an empty **public** repo on GitHub (no README, no .gitignore, no license — the kit has them).
2. Unzip the kit into a new folder, then:

```bash
git init -b main
git add .
git commit -m "chore: add project docs, agent rules and CI workflow"
git remote add origin https://github.com/<you>/<repo>.git
git push -u origin main
```

3. GitHub → **Settings → Secrets and variables → Actions → New repository secret**
   Name: `TEST_JWT_SECRET` · Value: any random 32+ char string (test-only; generate with
   `python -c "import secrets; print(secrets.token_urlsafe(48))"`). Do not reuse a real secret.
4. Add teammates: **Settings → Collaborators** (max 3 team members per the brief).
5. Optional but recommended: **Settings → Branches → Add rule** for `main` → require a pull request and require the status checks `Lint & test (Python 3.11)` and `Lint & test (Python 3.12)`.

> The first CI run will fail until Phase 0 adds `requirements-dev.txt`, `pyproject.toml` and a first test. That is expected.

## 2. Branching

| Branch | Purpose |
|---|---|
| `main` | Always green. Only changed through pull requests. |
| `phase/<N>-<slug>` | One per phase, e.g. `phase/2-auth-security`. Codex works here. |
| `fix/<slug>` | Small fixes after review. |
| `ci/deliberate-failure` | Throw-away branch for the failing-CI evidence. Never merged. |

## 3. Commits

Conventional commits, imperative mood, subject ≤ 72 chars:

```
feat(auth): issue JWT with sub, iat, exp, iss, jti
test(budget): cover exactly-at-budget and zero-allocation boundaries
fix(repo): filter category lookup by user_id
docs: add phase 4 summary
ci: cache pip dependencies
```

Rules: small commits; code and its tests together; never commit `.env`, `*.db`, `.venv`; check `git status` first.

## 4. The per-phase loop

```bash
git switch main && git pull
git switch -c phase/<N>-<slug>
# run the Codex phase prompt on this branch (see docs/CODEX_PROMPTS.md)
ruff check . && ruff format --check . && pytest -q      # run it yourself too
git push -u origin phase/<N>-<slug>
# open a Pull Request → wait for green CI → read the phase summary → merge
git switch main && git pull
git tag phase-<N>-done && git push --tags
```

Merge with **squash** or **merge commit** — pick one and keep it for the whole project.

## 5. CI evidence for the jury (do this near the end)

**Green run:** open the Actions tab on `main`, screenshot the passing run (both Python versions), copy the run URL.

**Deliberately failing run:**

```bash
git switch main && git pull
git switch -c ci/deliberate-failure
mkdir -p tests/unit
printf 'def test_deliberate_failure():\n    assert 1 == 2, "deliberate failure to demonstrate CI"\n' > tests/unit/test_ci_demo_failure.py
git add . && git commit -m "test: add deliberately failing test to demonstrate CI"
git push -u origin ci/deliberate-failure
```

Open a PR, screenshot the red run and the failing test output, then **close the PR without merging** and delete the branch. Put both run URLs in the README and on a slide.

## 6. Secrets policy

- Real secrets never go in the repo, the workflow file, tests, logs or screenshots.
- CI uses the test-only `TEST_JWT_SECRET`. Local runs use `.env` (git-ignored).
- If a secret is committed by mistake: rotate it, then remove it from history before submission.
