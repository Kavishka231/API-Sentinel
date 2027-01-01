# API Sentinel

API Sentinel checks your HTTP endpoints on a schedule, records latency and status, opens incidents when they fail, and sends alerts.

> **Status:** in development. Tick the roadmap as features are built.

## Features (version 1)

- User accounts and API monitors (URL, method, interval, timeout, expected status)
- Scheduled checks run by horizontally scalable workers
- Incidents opened after 3 consecutive failures, resolved after 2 successes
- Email and webhook alerts with retries
- Uptime percentage, p95 latency and incident history

## Tech stack

| Area | Choice | Why |
|---|---|---|
| Language | Python 3 with type hints, checked by mypy | Readable, safer refactoring |
| API | FastAPI + Pydantic | Validation and automatic API docs |
| Database | PostgreSQL + SQLAlchemy 2 + Alembic | Transactions, ORM, migrations |
| Queue | Celery + Redis | Background workers with retries |
| HTTP client | HTTPX | Strict timeouts |
| Tests | pytest + Testcontainers | Tests against real Postgres and Redis |
| Quality | Ruff, mypy | Linting, formatting, type checks |
| Delivery | Docker Compose, GitHub Actions | Reproducible builds and CI |

## Architecture

A **modular monolith**: one codebase, separate processes. It is simpler than microservices and each process can still scale on its own.

```mermaid
flowchart LR
  U[Client] --> A[API]
  A --> DB[(PostgreSQL)]
  S[Scheduler] -->|claim due monitors| DB
  S --> Q[(Redis queues)]
  Q --> W[Check workers]
  W --> T[Target APIs]
  W -->|results, incidents, outbox| DB
  R[Outbox relay] --> DB
  R --> Q
  Q --> N[Notification worker]
  N --> E[Email / Webhook]
```

### How a check works

1. The scheduler selects due monitors with `FOR UPDATE SKIP LOCKED` and moves `next_run_at` forward.
2. It queues a Celery task with `monitor_id` and `scheduled_at`.
3. A worker calls the target with a strict timeout.
4. In one transaction, it locks the monitor, saves the result, updates the failure count, opens or resolves an incident, and writes any alert to the outbox.
5. The outbox relay queues the alert, and the notification worker sends it.

### Reliability decisions

- **Duplicate jobs:** `UNIQUE (monitor_id, scheduled_at)` on results. A duplicate changes nothing.
- **Late results:** a result older than the last processed one is stored but does not change monitor state.
- **One open incident:** partial unique index on `incidents(monitor_id) WHERE resolved_at IS NULL`.
- **Lost alerts:** the outbox saves the alert in the same transaction as the incident.
- **Worker crash:** tasks use `acks_late` and `reject_on_worker_lost`, so unfinished work is delivered again.
- **Alert delivery:** retried until it succeeds or reaches the retry limit, then marked failed. A rare duplicate is possible.
- **Target down vs. our error:** a failed target is a normal result. Only internal errors retry the job.
- **Scheduler crash:** a check may be skipped if it stops between commit and enqueue. The next interval recovers.

## Data model

| Table | Key columns |
|---|---|
| users | id, email, password_hash |
| monitors | id, user_id, url, method, interval_s, timeout_ms, expected_status, state, failure_count, success_count, last_checked_at, next_run_at |
| check_results | monitor_id, scheduled_at, ok, status_code, latency_ms, error |
| incidents | id, monitor_id, started_at, resolved_at, cause |
| outbox | id, event_type, payload, created_at, published_at |

Index `monitors(next_run_at)` and `check_results(monitor_id, scheduled_at)`. Delete raw results after 30 days.

## API

| Method | Path | Purpose |
|---|---|---|
| POST | /auth/register, /auth/login | Accounts |
| GET, POST | /monitors | List and create |
| GET, PATCH, DELETE | /monitors/:id | Manage one monitor |
| GET | /monitors/:id/stats | Uptime and p95 latency |
| GET | /monitors/:id/incidents | Incident history |
| GET | /health/live, /health/ready | Health checks |

## Project structure

```
app/
  modules/        auth, monitors, checks, incidents, notifications
  infrastructure/ db, celery_app, http_client, logging
  processes/      api.py, scheduler.py, relay.py
  config.py
migrations/
tests/            unit, integration
pyproject.toml
docker-compose.yml
```

Each module keeps routes, business logic and database queries in separate files. Business rules such as incident transitions are pure functions, so they are easy to test.

## Security

- **SSRF protection:** allow only http/https, block private, loopback, link-local and metadata IP addresses, check the resolved IP at connection time, and re-check redirects.
- Hash passwords with Argon2.
- Check monitor ownership on every request.
- Rate limit the API, cap response size and set a minimum check interval.
- Keep secrets in environment variables and out of logs.

## Observability

Structured JSON logs, plus metrics for queue depth, scheduling delay, check duration and alert failures. Use an external service to watch API Sentinel itself.

## Testing

- **Unit:** incident state rules, URL validation
- **Integration:** duplicate jobs, concurrent schedulers, outbox delivery
- **Failure:** kill a worker mid-job, stop Redis, use a slow target
- **Load:** record real results here after testing

## Getting started

Run each long-running process in its own terminal. These commands are the target setup. They work once the scripts and Compose file exist.

```bash
cp .env.example .env   # Windows: copy .env.example .env
docker compose up -d postgres redis
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.processes.api:app --reload
python -m app.processes.scheduler
python -m app.processes.relay
celery -A app.infrastructure.celery_app worker -Q checks,notifications
pytest
```

Environment variables: `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`, `SMTP_URL`.

## Roadmap

- [ ] 1. Project setup, CI, database migrations
- [ ] 2. Authentication and monitor CRUD
- [ ] 3. Scheduler and check worker, with SSRF protection
- [ ] 4. Incidents, outbox and alerts
- [ ] 5. Statistics, metrics and retention
- [ ] 6. Failure tests, load test and deployment
