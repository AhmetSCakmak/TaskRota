# TaskRota architecture

This is a short overview for new team members (FR-49). The requirements are in
`Requirements_Analysis_TaskRota.md`, and the API reference is generated at `/docs` on a running
backend.

## Parts

```mermaid
flowchart LR
    Browser["Browser<br/>React + TypeScript (Vite)"] -->|HTTPS, JSON, JWT| API["API<br/>FastAPI"]
    API --> DB[("PostgreSQL")]
    Scheduler["Scheduler<br/>APScheduler, every 10 min"] --> DB
    API --> LLM["AI provider<br/>Google Gemini (or Claude)"]
    Scheduler --> LLM
    API --> Mail["SMTP e-mail"]
    Scheduler --> Mail
    Timer["GitHub Actions timer<br/>every 30 min"] -.->|POST /api/internal/scheduler/run| API
```

| Part | Where | Notes |
|---|---|---|
| Frontend | `frontend/` | React 19, React Router, Tailwind, Axios. Built as static files. |
| API | `backend/app/` | FastAPI. Every endpoint is under `/api`. |
| Database | PostgreSQL | SQLite is used in tests and for quick local runs. The schema is managed by Alembic (`backend/migrations/`). |
| Scheduler | `backend/app/services/scheduler.py` | Runs inside the API by default. `python -m app.worker` runs it as its own process. |
| AI | `backend/app/services/ai.py` | One interface (`LLMClient`) with a Gemini and a Claude implementation. |
| E-mail | `backend/app/services/email.py` | `console` (logs) or `smtp`. |

## Backend layers (NFR-12)

```
routers/       HTTP only: parse input, check who may do what, shape output
   │
services/      the rules: rotation, statistics, reminders, AI, scheduler
   │
repositories.py  every database query (SQLAlchemy); nothing else builds SQL
   │
models.py      the tables (Section 5.1 of the requirements)
```

- `deps.py` gives each request its user (from the JWT) and the membership checks. A non-member
  gets 404 for anything in a group (FR-30). An action only the owner may do returns 403 (FR-31).
- `schemas.py` has every request and response shape. Pydantic validates all input (NFR-03).
- `timeutil.py` holds all time handling. The database stores naive UTC; due dates and times are
  in the group's time zone. Tests freeze "now" with `timeutil.freeze`.

## Key rules and where they live

| Rule | Code |
|---|---|
| Periods, generating turns up to 5 weeks ahead, never twice (FR-16) | `services/rotation.py`: `generate_for_job` |
| Fair rotation (FR-17) | `rotation.py`: `RotationState.choose` |
| Re-planning when members join or leave (FR-18) | `rotation.py`: `replan_future` |
| Overdue worked out when read, not stored (FR-22) | `services/views.py` |
| Claiming an open job, first wins (FR-14) | `routers/jobs.py`: one conditional `UPDATE` |
| Swaps, skips, expiry (FR-26 to FR-28) | `routers/requests.py` |
| Effort shares and statistics (FR-25, FR-29, FR-40) | `services/stats.py` |
| Reminders, at most one of each kind per turn (FR-33 to FR-35) | `services/notify.py` |
| AI drafts, validation, fallback and limits (FR-36 to FR-43, NFR-06, NFR-14) | `services/ai.py`, `services/ratelimit.py`, `routers/ai.py` |

## Frontend structure

| Path | Contents |
|---|---|
| `src/api/` | `client.ts` (Axios, token, error messages), `endpoints.ts`, `types.ts`; `mocks/` for tests (MSW) |
| `src/features/` | Login state (`auth/AuthContext`) and navigation data (`AppData`) |
| `src/components/` | Layout, UI parts, the calendar, job form, AI quick-add, swap dialog |
| `src/pages/` | One file per screen (UI-01 to UI-10) |
| `e2e/` | Playwright end-to-end test (FR-46) and the user-guide screenshots |

## Tests and CI

| What | Command | In CI |
|---|---|---|
| Backend unit and API tests, coverage ≥ 80 % | `cd backend && .venv/bin/pytest --cov=app` | every PR |
| Frontend component tests (Vitest + MSW) | `cd frontend && npx vitest run` | every PR |
| End-to-end core flow, desktop and phone | `cd frontend && PYTHON=.venv/bin/python npm run e2e` | every PR |
| Lint, formatting, type check, build | `ruff`, `npm run lint`, `npm run build` | every PR |
| Migrations match the models on PostgreSQL | `alembic upgrade head && alembic check` | every PR |
| Dependency audit, secret scan | `pip-audit`, `npm audit`, gitleaks | every PR |
| AI evaluation, ≥ 85 % field accuracy (NFR-13) | `cd backend && python -m eval.run_eval` | PRs touching AI, weekly |
| Smoke test of the live site | `python backend/scripts/smoke_test.py <API URL>` | after each push to `main` |

## Deployment

`render.yaml` describes the production setup on Render's free plans: PostgreSQL, the API and the
static website. Render redeploys on every push to `main`. The free API sleeps when idle, so
`.github/workflows/scheduler.yml` wakes it every 30 minutes to run the scheduler. A run after a
sleep catches up on everything missed (FR-48).

Secrets live only in environment variables: the Render dashboard and GitHub repository secrets
(NFR-02). `backend/.env.example` lists them all.
