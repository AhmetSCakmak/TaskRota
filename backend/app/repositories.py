"""Data access (NFR-12: routers -> services -> repositories).

Every database query of the app lives here, so routers and services contain only rules and
never build SQL themselves. Functions take the session as their first argument and return
model objects; committing stays with the caller.
"""

from datetime import date, datetime

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models import (
    Category,
    EmailCode,
    Group,
    HistoryEntry,
    Invitation,
    Job,
    JobInstance,
    Membership,
    Reminder,
    Request,
    User,
    WeeklySummary,
)

# ---------- users ----------


def user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.email) == email.lower()))


# ---------- groups and memberships ----------


def group_by_invite_code(db: Session, code: str) -> Group | None:
    return db.scalar(select(Group).where(Group.invite_code == code))


def all_groups(db: Session) -> list[Group]:
    return list(db.scalars(select(Group)))


def membership(db: Session, group_id: int, user_id: int) -> Membership | None:
    return db.scalar(
        select(Membership).where(Membership.group_id == group_id, Membership.user_id == user_id)
    )


def open_instance_count(db: Session, group_id: int) -> int:
    return (
        db.scalar(
            select(func.count(JobInstance.instance_id))
            .join(Job, JobInstance.job_id == Job.job_id)
            .where(
                Job.group_id == group_id,
                Job.deleted_at.is_(None),
                JobInstance.status == "unassigned",
            )
        )
        or 0
    )


# ---------- invitations ----------


def invitation_by_token_hash(db: Session, token_hash: str) -> Invitation | None:
    return db.scalar(select(Invitation).where(Invitation.token_hash == token_hash))


def pending_invitations(db: Session, group_id: int) -> list[Invitation]:
    return list(
        db.scalars(
            select(Invitation)
            .where(Invitation.group_id == group_id, Invitation.status == "pending")
            .order_by(Invitation.sent_at.desc())
        )
    )


# ---------- categories ----------


def category_by_name(db: Session, name: str) -> Category | None:
    return db.scalar(select(Category).where(Category.name.ilike(name.strip())))


def all_categories(db: Session) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.category_id)))


def category_names(db: Session) -> set[str]:
    return set(db.scalars(select(Category.name)))


# ---------- jobs and instances ----------


def active_jobs(db: Session, group_id: int) -> list[Job]:
    return list(
        db.scalars(
            select(Job)
            .where(Job.group_id == group_id, Job.deleted_at.is_(None))
            .order_by(Job.job_type.desc(), Job.title)
        )
    )


def active_recurring_jobs(db: Session) -> list[Job]:
    return list(
        db.scalars(select(Job).where(Job.job_type == "recurring", Job.deleted_at.is_(None)))
    )


def instances_query(
    group_ids: list[int], start: datetime | None = None, end: datetime | None = None
) -> Select:
    """Instances of the given groups, due in [start, end), soonest first. Callers may add
    further conditions before running it."""
    q = (
        select(JobInstance)
        .join(Job, JobInstance.job_id == Job.job_id)
        .where(Job.group_id.in_(group_ids))
        .order_by(JobInstance.due_at)
    )
    if start is not None:
        q = q.where(JobInstance.due_at >= start)
    if end is not None:
        q = q.where(JobInstance.due_at < end)
    return q


def instances(
    db: Session,
    group_ids: list[int],
    start: datetime | None = None,
    end: datetime | None = None,
    *,
    assignee_id: int | None = None,
    open_only: bool = False,
) -> list[JobInstance]:
    q = instances_query(group_ids, start, end)
    if assignee_id is not None:
        q = q.where(JobInstance.assignee_id == assignee_id)
    if open_only:
        q = q.where(JobInstance.status == "unassigned", Job.deleted_at.is_(None))
    return list(db.scalars(q))


def assigned_due_between(db: Session, start: datetime, end: datetime) -> list[JobInstance]:
    """Not-done, assigned instances due in [start, end]: reminder candidates."""
    return list(
        db.scalars(
            select(JobInstance).where(
                JobInstance.status == "assigned",
                JobInstance.due_at <= end,
                JobInstance.due_at >= start,
            )
        )
    )


# ---------- requests ----------


def pending_requests(db: Session) -> list[Request]:
    return list(db.scalars(select(Request).where(Request.status == "pending")))


def pending_request_for(db: Session, instance_id: int) -> Request | None:
    return db.scalar(
        select(Request).where(Request.instance_id == instance_id, Request.status == "pending")
    )


def pending_requests_touching(db: Session, instance_id: int) -> list[Request]:
    """Pending requests that offer the instance or name it as the job in return."""
    return list(
        db.scalars(
            select(Request).where(
                Request.status == "pending",
                (Request.instance_id == instance_id) | (Request.return_instance_id == instance_id),
            )
        )
    )


def requests_newest_first(db: Session) -> list[Request]:
    return list(db.scalars(select(Request).order_by(Request.created_at.desc())))


def accepted_swaps(db: Session, group_id: int, start: datetime, end: datetime) -> list[Request]:
    return list(
        db.scalars(
            select(Request)
            .join(JobInstance, Request.instance_id == JobInstance.instance_id)
            .join(Job, JobInstance.job_id == Job.job_id)
            .where(
                Job.group_id == group_id,
                Request.type == "swap",
                Request.status == "accepted",
                Request.resolved_at >= start,
                Request.resolved_at < end,
            )
        )
    )


# ---------- history ----------


def history_query(group_id: int, start: datetime, end: datetime) -> Select:
    return (
        select(HistoryEntry)
        .join(JobInstance, HistoryEntry.instance_id == JobInstance.instance_id)
        .join(Job, JobInstance.job_id == Job.job_id)
        .where(
            Job.group_id == group_id,
            HistoryEntry.recorded_at >= start,
            HistoryEntry.recorded_at < end,
        )
        .order_by(HistoryEntry.recorded_at.desc(), HistoryEntry.history_id.desc())
    )


def history_between(
    db: Session, group_id: int, start: datetime, end: datetime
) -> list[HistoryEntry]:
    return list(db.scalars(history_query(group_id, start, end)))


def history_page(
    db: Session,
    group_id: int,
    start: datetime,
    end: datetime,
    *,
    member_id: int | None,
    offset: int,
    limit: int,
) -> list[HistoryEntry]:
    q = history_query(group_id, start, end)
    if member_id is not None:
        q = q.where(HistoryEntry.member_id == member_id)
    return list(db.scalars(q.offset(offset).limit(limit)))


# ---------- reminders and summaries ----------


def reminder_for(db: Session, instance_id: int, kind: str) -> Reminder | None:
    return db.scalar(
        select(Reminder).where(Reminder.instance_id == instance_id, Reminder.kind == kind)
    )


def summary_for(db: Session, group_id: int, week_start: date) -> WeeklySummary | None:
    return db.scalar(
        select(WeeklySummary).where(
            WeeklySummary.group_id == group_id, WeeklySummary.week_start == week_start
        )
    )


def latest_summary(db: Session, group_id: int) -> WeeklySummary | None:
    return db.scalar(
        select(WeeklySummary)
        .where(WeeklySummary.group_id == group_id)
        .order_by(WeeklySummary.week_start.desc())
        .limit(1)
    )


# ---------- e-mail codes ----------


def latest_code(db: Session, user_id: int, purpose: str) -> EmailCode | None:
    return db.scalar(
        select(EmailCode)
        .where(EmailCode.user_id == user_id, EmailCode.purpose == purpose)
        .order_by(EmailCode.created_at.desc(), EmailCode.code_id.desc())
        .limit(1)
    )


def unused_codes(db: Session, user_id: int, purpose: str) -> list[EmailCode]:
    return list(
        db.scalars(
            select(EmailCode).where(
                EmailCode.user_id == user_id,
                EmailCode.purpose == purpose,
                EmailCode.used_at.is_(None),
            )
        )
    )


def requests_to(db: Session, user_id: int) -> list[Request]:
    """Pending requests addressed to this user personally."""
    return list(
        db.scalars(select(Request).where(Request.status == "pending", Request.target_id == user_id))
    )
