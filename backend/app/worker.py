"""The scheduler as its own process (FR-47, FR-48): ``python -m app.worker``.

Use it when the API runs with SCHEDULER_ENABLED=false, e.g. a paid background worker. On free
hosting where no worker is available, keep the scheduler inside the API, or call
POST /api/internal/scheduler/run from a timer (see .github/workflows/scheduler.yml).
"""

import logging

from apscheduler.schedulers.blocking import BlockingScheduler

from app.services.scheduler import run_once

logging.basicConfig(level=logging.INFO)


def main() -> None:
    run_once()  # catch up on anything missed while the worker was down
    sched = BlockingScheduler(timezone="UTC")
    sched.add_job(run_once, "interval", minutes=10, id="taskrota", coalesce=True, max_instances=1)
    sched.start()


if __name__ == "__main__":
    main()
