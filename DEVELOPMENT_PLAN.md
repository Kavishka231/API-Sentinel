# API Sentinel: Development Plan

Assumes 1–2 hours a day, 5 days a week, for 6 weeks. Take longer if you need to. Understanding matters more than speed.

## Commits and branches

- **Commits:** no target is required. This plan naturally produces about 60–100. One commit is one logical change that runs.
- **Never pad or backdate history.** Reviewers can spot it.
- **Branches:** `main` (always working) plus one short-lived branch per feature, about 12 in total. No `develop` branch is needed for a solo project.

## Daily routine

1. Pick one task and write what "done" means (5 min).
2. Build it with a test (60–90 min).
3. Run `ruff check .`, `mypy app` and `pytest`.
4. Commit, push and note what to do next.

A day spent debugging or learning still counts, even without a commit.

## Schedule

| Week | Day 1 | Day 2 | Day 3 | Day 4 | Day 5 |
|---|---|---|---|---|---|
| 1: Foundation | Repo, README, project layout | FastAPI health endpoint | Docker Compose: Postgres, Redis | SQLAlchemy and first migration | CI: Ruff, mypy, pytest |
| 2: Monitors | Registration | Login and tokens | Create and list monitors | Update, delete, ownership checks | URL validation and SSRF tests |
| 3: Checks | HTTP check function | Save results | Celery worker | Scheduler with row locking | Duplicate and timeout tests |
| 4: Incidents | State rules as pure functions | Open and resolve incidents | Outbox table and relay | Webhook alerts | Email alerts and retries |
| 5: Insight and safety | Uptime and p95 stats | Incident history endpoint | Structured logs and metrics | Rate limits and data retention | Security review |
| 6: Finish | Failure tests | Load test, record results | Production Docker setup | Deploy | README, diagram, demo video |

## Branch list

`chore/project-setup`, `chore/ci`, `feature/auth`, `feature/monitors`, `feature/ssrf-protection`, `feature/check-worker`, `feature/scheduler`, `feature/incidents`, `feature/alerts`, `feature/stats`, `feature/observability`, `chore/deployment`

## Workflow for each feature

```bash
git switch main
git pull
git switch -c feature/auth
# work, then:
git add -p            # new files need: git add <file>
git commit -m "feat(auth): add user registration"
git push -u origin feature/auth
```

Open a pull request, read your own diff, wait for CI to pass, then merge. Use a merge commit so your history stays visible.

## Commit messages

- `feat(monitors): add create endpoint`
- `fix(scheduler): prevent double claim of a monitor`
- `test(incidents): cover recovery after failures`
- `docs: explain outbox design`

Avoid messages like `update`, `changes` or `final`.

## Definition of done for a feature

- It works and has tests, including failure cases.
- CI passes.
- No secrets are committed.
- Docs are updated.
- You can explain every line.

## What makes the project meaningful

- A deployed demo that monitors real endpoints
- GitHub issues for tasks and bugs
- Short decision notes in `docs/decisions/` (what you chose, what you rejected, why)
- Measured results only
- A release tag, `v1.0.0`, when week 6 is complete
