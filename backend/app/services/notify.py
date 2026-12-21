"""Scheduled work: reminders, request expiry and weekly summaries (FR-33 to FR-35, FR-40 to
FR-42). Every function is idempotent, so running it again after a restart is safe (FR-48)."""

import logging
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import repositories as repo
from app.config import get_settings
from app.models import Group, JobInstance, Reminder, WeeklySummary
from app.services import ai
from app.services.email import EmailError, send_email
from app.services.stats import weekly_metrics
from app.timeutil import local_today, utc_to_local, utcnow, week_start

log = logging.getLogger("taskrota.notify")


def _reminder_text(inst: JobInstance, kind: str) -> tuple[str, str]:
    job = inst.job
    when = utc_to_local(inst.due_at, job.group.time_zone).strftime("%a %d %b %H:%M")
    link = f"{get_settings().frontend_url}/my-jobs"
    if kind == "due_soon":
        return (
            f"Reminder: {job.title} is due {when}",
            f'Your job "{job.title}" in {job.group.name} is due {when}.\n\n{link}\n',
        )
    return (
        f"Overdue: {job.title}",
        f'Your job "{job.title}" in {job.group.name} was due {when} and is not done yet.\n\n'
        f"{link}\n",
    )


def send_reminders(db: Session) -> int:
    s = get_settings()
    now = utcnow()
    window = now + timedelta(hours=s.reminder_window_hours)
    # Not older than a week, so very old turns are not nagged about.
    rows = repo.assigned_due_between(db, now - timedelta(days=7), window)
    sent = 0
    for inst in rows:
        if inst.job.deleted_at is not None or inst.assignee is None:
            continue
        kind = "overdue" if inst.due_at < now else "due_soon"
        rem = repo.reminder_for(db, inst.instance_id, kind)
        if rem is None:
            # A late instance gets only the overdue e-mail, not a "due soon" one as well.
            rem = Reminder(instance_id=inst.instance_id, user_id=inst.assignee_id, kind=kind)
            db.add(rem)
            try:
                db.flush()
            except IntegrityError:
                db.rollback()
                continue
        if rem.status == "sent" or rem.attempts >= s.reminder_max_attempts:
            continue
        if not inst.assignee.reminder_emails:  # FR-35
            rem.status = "skipped"
            continue
        subject, body = _reminder_text(inst, kind)
        rem.attempts += 1
        try:
            send_email(inst.assignee.email, subject, body)
            rem.status = "sent"
            rem.sent_at = now
            sent += 1
        except EmailError as e:
            rem.status = "failed"
            log.warning("Reminder %s failed (attempt %s): %s", rem.reminder_id, rem.attempts, e)
    db.flush()
    return sent


def make_weekly_summaries(db: Session) -> int:
    """For the week that just ended, one summary per group (unique group + week)."""
    made = 0
    for group in repo.all_groups(db):
        last_week = week_start(local_today(group.time_zone)) - timedelta(weeks=1)
        exists = repo.summary_for(db, group.group_id, last_week)
        if exists is None:
            metrics = weekly_metrics(db, group, last_week)
            text = None
            if group.ai_enabled:
                try:
                    text = ai.weekly_summary(metrics)
                except ai.AIUnavailable:
                    text = None  # the plain metrics are shown instead
            exists = WeeklySummary(
                group_id=group.group_id, week_start=last_week, metrics=metrics, summary_text=text
            )
            db.add(exists)
            db.flush()
            made += 1
        if group.summary_email_enabled and exists.digest_sent_at is None:
            _send_digest(group, exists)
            exists.digest_sent_at = utcnow()
    db.flush()
    return made


def _send_digest(group: Group, summary: WeeklySummary) -> None:
    """FR-42: to every member except those who turned the digest off."""
    lines = [
        f"- {m['name']}: {round(m['share'] * 100)}% of effort, {m['completed']} done"
        for m in summary.metrics["members"]
    ]
    text = summary.summary_text or "This week's numbers:"
    label = "AI-generated summary" if summary.summary_text else "Summary"
    body = (
        f"{label} for {group.name}, week of {summary.week_start:%d %b %Y}\n\n{text}\n\n"
        + "\n".join(lines)
        + f"\n\nFair share: {round(summary.metrics['fair_share'] * 100)}%\n"
    )
    for m in group.memberships:
        if m.user.digest_emails:
            try:
                send_email(m.user.email, f"Weekly summary: {group.name}", body)
            except EmailError as e:
                log.warning("Digest to user %s failed: %s", m.user_id, e)
