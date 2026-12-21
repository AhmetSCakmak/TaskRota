# TaskRota backend

FastAPI + SQLAlchemy + PostgreSQL. The tables follow the ER model in Section 5.1 of
`Requirements_Analysis_TaskRota.md`; requirement IDs (FR-xx) are noted in the code.

## Run it

Everything at once, from the repository root (needs Docker):

```bash
docker compose up --build
```

API docs (OpenAPI, FR-49): http://localhost:8000/docs

Backend only, without Docker (uses a local SQLite file):

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env    # uses a local SQLite file by default
.venv/bin/uvicorn app.main:app --reload
```

Tests, lint and coverage:

```bash
.venv/bin/pytest -p no:logging --cov=app
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

After changing `app/models.py`, make a migration:

```bash
.venv/bin/alembic revision --autogenerate -m "what changed"
```

## Layout

| Path | Contents |
|---|---|
| `app/models.py` | Tables |
| `app/schemas.py` | Request and response shapes |
| `app/routers/` | Endpoints: `auth`, `groups`, `jobs`, `requests`, `history`, `ai`, `internal` |
| `app/repositories.py` | Every database query |
| `app/worker.py` | The scheduler as its own process (`python -m app.worker`) |
| `eval/` | AI evaluation set and scorer (`python -m eval.run_eval`) |
| `scripts/` | `seed_demo.py` (demo data), `smoke_test.py` (checks a live API) |
| `app/services/rotation.py` | Periods, instance generation, the rotation rule (FR-16 to FR-18) |
| `app/services/stats.py` | Effort shares and statistics |
| `app/services/notify.py` | Reminders and weekly summaries |
| `app/services/scheduler.py` | Background runs every 10 minutes, with catch-up after downtime |
| `app/services/ai.py` | Provider-independent AI layer with fallbacks |
| `migrations/` | Alembic migrations |

## Rules and decisions in the code

- **Periods.** A recurring job's periods start on its start date and repeat daily, weekly or
  monthly. Each turn is due on the first day of its period at the due time, in the group's time
  zone (Europe/Istanbul). A period ends when the next one starts.
- **A new job does not start overdue.** Turns already due when the job is created are not
  created; turns missed later while the scheduler was down are.
- **Rotation (FR-17).** Oldest most-recent turn first, then fewest turns, then join order.
  Swaps and skips change the assignee, never the turn holder.
- **Re-planning (FR-18).** When someone joins or leaves, future, not-done, not-swapped turns are
  re-planned. A swapped turn stays as it is.
- **Undo.** "Mark as done" can be undone by the assignee for 24 hours (`UNDO_HOURS` in
  `routers/jobs.py`). The spec does not set this limit yet.
- **Requests to everyone** can only be accepted; one member cannot reject them for everyone.
- **Non-members get 404**, not 403, on group endpoints, so group ids cannot be probed (FR-30).

## AI

The app uses **Google Gemini** (`gemini-3.5-flash-lite`) on the free tier.

1. Create a free API key at https://aistudio.google.com/apikey (a Google account is enough).
2. In `backend/.env` set `AI_PROVIDER=gemini` and `GEMINI_API_KEY=<your key>`.

Things to know about the free tier:

- **Privacy:** Google may use free-tier prompts and answers to improve its products. The app
  sends only job descriptions, titles, first names and numbers, never e-mail addresses or last
  names. Tell users in the privacy notice, and use made-up data in demos.
- **Limits:** the free tier has per-minute and per-day request limits. When a limit is hit, the
  app falls back to the normal form, effort 2 and plain weekly numbers, so nothing breaks.
- **Model names change:** check https://ai.google.dev/gemini-api/docs/models and set `AI_MODEL`
  if the model is renamed.

Claude is still supported: `AI_PROVIDER=anthropic`, `ANTHROPIC_API_KEY` and
`AI_MODEL=claude-haiku-5-5`. With `AI_PROVIDER=none` all AI features are off.

## E-mail

`EMAIL_BACKEND=console` logs e-mails instead of sending them. Set `EMAIL_BACKEND=smtp` and the
`SMTP_*` values to send real e-mail.

On Render's free plan use Brevo with `SMTP_PORT=2525` (set in `render.yaml`): Render blocks ports
25, 465 and 587 there, so Gmail works only locally. Failed e-mails are in the API's log.
