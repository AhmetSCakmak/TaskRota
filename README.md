# TaskRota

A web app that shares household and group jobs fairly: recurring jobs rotate among members,
one-time jobs can be claimed, members can swap or skip turns, and an AI turns plain text into
jobs.

| Document | Contents |
|---|---|
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | How to use the app, with screenshots |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the code is organised, tests, CI, deployment |
| [backend/README.md](backend/README.md) | Running the backend, configuration, AI and e-mail setup |
| [Requirements_Analysis_TaskRota.md](Requirements_Analysis_TaskRota.md) | Requirements |

## Quick start

With Docker:

```bash
docker compose up --build
```

Open http://localhost:5173 (website) and http://localhost:8000/docs (API).

Without Docker, in two terminals:

```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && DATABASE_URL=sqlite:///./taskrota.db .venv/bin/uvicorn app.main:app --port 8000
```

```bash
cd frontend && npm ci && npm run dev
```

Demo data: `cd backend && .venv/bin/python scripts/seed_demo.py`.
