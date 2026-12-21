"""Background jobs (FR-16, FR-28, FR-33, FR-41, FR-48).

Every run does all the work that is due now, not only the work of its own time slot, so a run
after a restart or sleep catches up what was missed. Running more than once is safe.
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.db import SessionLocal

log = logging.getLogger("taskrota.scheduler")


def run_once() -> dict:
    from app.routers.requests import expire_stale
    from app.services.notify import make_weekly_summaries, send_reminders
    from app.services.rotation import generate_all

    result = {}
    for name, fn in (
        ("instances", generate_all),
        ("expired_requests", expire_stale),
        ("reminders", send_reminders),
        ("summaries", make_weekly_summaries),
    ):
        with SessionLocal() as db:
            try:
                result[name] = fn(db)
                db.commit()
            except Exception:  # one failing step must not stop the others
                db.rollback()
                log.exception("Scheduler step %s failed", name)
                result[name] = "error"
    log.info("Scheduler run: %s", result)
    return result


def start_scheduler() -> BackgroundScheduler:
    sched = BackgroundScheduler(timezone="UTC")
    sched.add_job(run_once, "interval", minutes=10, id="taskrota", coalesce=True, max_instances=1)
    sched.start()
    # Catch up immediately after start-up.
    sched.add_job(run_once, id="startup", max_instances=1)
    return sched
