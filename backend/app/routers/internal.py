"""Endpoints for machines, not people."""

import hmac

from fastapi import APIRouter, Header, HTTPException, status

from app.config import get_settings
from app.services.scheduler import run_once

router = APIRouter(prefix="/internal", tags=["internal"])


@router.post("/scheduler/run")
def run_scheduler(x_scheduler_token: str = Header(default="")):
    """Runs every scheduler step once (FR-48). Lets a free timer wake a sleeping server and
    catch up. Off unless SCHEDULER_TOKEN is set."""
    token = get_settings().scheduler_token
    if not token or not hmac.compare_digest(x_scheduler_token, token):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")
    return run_once()
