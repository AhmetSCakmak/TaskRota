import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import repositories as repo
from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.https import ForceHTTPS
from app.models import DEFAULT_CATEGORIES, Category
from app.routers import ai, auth, groups, history, internal, jobs, requests

logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)


def seed_categories() -> None:
    with SessionLocal() as db:
        have = repo.category_names(db)
        for name in DEFAULT_CATEGORIES:
            if name not in have:
                db.add(Category(name=name))
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if engine.url.get_backend_name() == "sqlite":
        if engine.url.database in (None, "", ":memory:"):
            Base.metadata.create_all(engine)  # tests: a fresh in-memory database
        else:
            from app.migrate import upgrade_sqlite

            upgrade_sqlite(engine, engine.url.render_as_string(hide_password=False))
    seed_categories()
    scheduler = None
    if get_settings().scheduler_enabled:
        from app.services.scheduler import start_scheduler

        scheduler = start_scheduler()
    yield
    if scheduler is not None:
        scheduler.shutdown(wait=False)


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title="TaskRota API", version="0.1.0", lifespan=lifespan)
    if s.force_https:
        app.add_middleware(ForceHTTPS)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=s.cors_origin_list,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for r in (
        auth.router,
        groups.router,
        jobs.router,
        requests.router,
        history.router,
        ai.router,
        internal.router,
    ):
        app.include_router(r, prefix="/api")

    @app.get("/api/health", tags=["health"])
    def health():
        return {"status": "ok"}

    return app


app = create_app()
