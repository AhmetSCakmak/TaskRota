"""Recurring jobs: periods, instance generation and the fair rotation rule.

Rotation rule (FR-17): the next turn goes to the participant whose most recent turn of the job
is the oldest. Participants who never had a turn come first. Ties are broken by the fewest turns
of the job, then by the order in which members joined the rotation. Swaps and skips change the
assignee of an instance, never its turn holder, so they do not change whose turn comes next.

Periods: a job's periods start on ``start_date`` and repeat every day, week or month. Each
instance is due on its period's first day at ``due_time`` (group time zone). A period ends when
the next one starts.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app import repositories as repo
from app.config import get_settings
from app.models import Group, Job, JobInstance, RotationEntry
from app.timeutil import add_months, local_to_utc, local_today, utcnow


def next_period_start(job: Job, period_start: date) -> date:
    if job.frequency == "daily":
        return period_start + timedelta(days=1)
    if job.frequency == "weekly":
        return period_start + timedelta(weeks=1)
    # monthly: count from start_date so 31 Jan -> 28 Feb -> 31 Mar
    assert job.start_date is not None
    n = (period_start.year - job.start_date.year) * 12 + period_start.month - job.start_date.month
    return add_months(job.start_date, n + 1)


def period_starts(job: Job, until: date) -> list[date]:
    assert job.start_date is not None
    out: list[date] = []
    d = job.start_date
    while d <= until:
        out.append(d)
        d = next_period_start(job, d)
    return out


def instance_due_at(job: Job, period_start: date) -> datetime:
    assert job.due_time is not None
    return local_to_utc(period_start, job.due_time, job.group.time_zone)


def period_end_utc(instance: JobInstance) -> datetime:
    """When a recurring instance's period ends; one-time jobs: 24 hours after the due time."""
    job = instance.job
    if job.job_type != "recurring" or instance.period_start is None:
        return instance.due_at + timedelta(hours=24)
    nxt = next_period_start(job, instance.period_start)
    return local_to_utc(nxt, job.due_time, job.group.time_zone)


def horizon_end(group: Group) -> date:
    return local_today(group.time_zone) + timedelta(weeks=get_settings().planning_horizon_weeks)


@dataclass
class _Turns:
    last: date | None = None
    count: int = 0


@dataclass
class RotationState:
    """Who had which turns, so successive choices can be made without re-querying."""

    order: list[int]  # participant user ids in join order
    turns: dict[int, _Turns] = field(default_factory=dict)

    def record(self, user_id: int, period: date) -> None:
        t = self.turns.setdefault(user_id, _Turns())
        t.count += 1
        if t.last is None or period > t.last:
            t.last = period

    def choose(self, exclude: set[int] | None = None) -> int | None:
        exclude = exclude or set()
        candidates = [u for u in self.order if u not in exclude]
        if not candidates:
            return None

        def key(u: int):
            t = self.turns.get(u, _Turns())
            return (t.last is not None, t.last or date.min, t.count, self.order.index(u))

        return min(candidates, key=key)


def build_state(job: Job, ignore_ids: set[int] | None = None) -> RotationState:
    ignore_ids = ignore_ids or set()
    state = RotationState(order=[e.user_id for e in job.rotation])
    for inst in job.instances:
        if inst.instance_id in ignore_ids or inst.turn_holder_id is None:
            continue
        if inst.period_start is not None:
            state.record(inst.turn_holder_id, inst.period_start)
    return state


def _set_turn(inst: JobInstance, user_id: int | None) -> None:
    inst.turn_holder_id = user_id
    inst.assignee_id = user_id
    if inst.status != "done":
        inst.status = "assigned" if user_id else "unassigned"


def generate_for_job(db: Session, job: Job, until: date | None = None) -> int:
    """Create the missing instances of a recurring job up to the horizon. Idempotent (FR-16)."""
    if job.job_type != "recurring" or job.deleted_at is not None:
        return 0
    until = until or horizon_end(job.group)
    created = job.created_at or utcnow()
    existing = {i.period_start for i in job.instances}
    state = build_state(job)
    made = 0
    for p in period_starts(job, until):
        # Turns that were already due when the job was created are never created, so a new
        # job does not start overdue. Later missed periods are still caught up (FR-48).
        if p in existing or instance_due_at(job, p) < created:
            continue
        holder = state.choose()
        inst = JobInstance(
            job=job,
            period_start=p,
            due_at=instance_due_at(job, p),
            effort_rating=job.effort_rating,
            status="unassigned",
        )
        _set_turn(inst, holder)
        db.add(inst)
        if holder is not None:
            state.record(holder, p)
        made += 1
    db.flush()
    return made


def replan_future(db: Session, job: Job) -> None:
    """Re-plan future, not-done, not-swapped instances by the rotation rule (FR-18)."""
    if job.job_type != "recurring":
        return
    now = utcnow()
    participants = {e.user_id for e in job.rotation}
    replan = sorted(
        (i for i in job.instances if i.status != "done" and i.due_at > now and not i.reassigned),
        key=lambda i: i.period_start,
    )
    state = build_state(job, ignore_ids={i.instance_id for i in replan})
    for inst in replan:
        holder = state.choose()
        _set_turn(inst, holder)
        if holder is not None:
            state.record(holder, inst.period_start)
    # Instances that are not re-planned (overdue or swapped) but belong to someone who is no
    # longer a participant go to the next participant by the rule; the turn holder stays.
    for inst in job.instances:
        if inst.status == "done" or inst in replan:
            continue
        if inst.assignee_id is not None and inst.assignee_id not in participants:
            nxt = state.choose()
            inst.assignee_id = nxt
            inst.status = "assigned" if nxt else "unassigned"
    db.flush()


def next_member_after(inst: JobInstance) -> int | None:
    """The turn holder of the job's next instance, shown as "next" on My jobs."""
    if inst.job.job_type != "recurring" or inst.period_start is None:
        return None
    later = [i for i in inst.job.instances if i.period_start and i.period_start > inst.period_start]
    if later:
        return min(later, key=lambda i: i.period_start).turn_holder_id
    state = build_state(inst.job)
    return state.choose()


def add_member_to_rotations(db: Session, group: Group, user_id: int) -> None:
    for job in group.jobs:
        if job.deleted_at is None and job.job_type == "recurring" and job.uses_all_members:
            if all(e.user_id != user_id for e in job.rotation):
                job.rotation.append(RotationEntry(user_id=user_id, joined_at=utcnow()))
                db.flush()
                replan_future(db, job)


def remove_member_from_group(db: Session, group: Group, user_id: int) -> None:
    """Membership and rotation entries go; history stays (Section 5.1)."""
    for job in group.jobs:
        if job.deleted_at is not None:
            continue
        before = len(job.rotation)
        job.rotation[:] = [e for e in job.rotation if e.user_id != user_id]
        if job.job_type == "recurring":
            if len(job.rotation) != before or any(i.assignee_id == user_id for i in job.instances):
                db.flush()
                replan_future(db, job)
        else:
            for inst in job.instances:
                if inst.status != "done" and inst.assignee_id == user_id:
                    inst.assignee_id = None
                    inst.status = "unassigned"
    m = repo.membership(db, group.group_id, user_id)
    if m is not None:
        db.delete(m)
    db.flush()


def generate_all(db: Session) -> int:
    """Scheduler entry point: extend every active recurring job to the horizon."""
    return sum(generate_for_job(db, j) for j in repo.active_recurring_jobs(db))
