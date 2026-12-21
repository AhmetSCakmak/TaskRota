"""Turns database rows into API objects. Overdue and lateness are derived here (FR-22)."""

from app.models import JobInstance, Membership, User
from app.schemas import InstanceOut, UserBrief
from app.services.rotation import next_member_after
from app.timeutil import days_late, utc_to_local, utcnow


def brief(user: User | None) -> UserBrief | None:
    return UserBrief.model_validate(user) if user is not None else None


def is_overdue(inst: JobInstance) -> bool:
    return inst.status != "done" and inst.due_at < utcnow()


def instance_out(inst: JobInstance, viewer: User, membership: Membership | None) -> InstanceOut:
    job = inst.job
    group = job.group
    now = utcnow()
    overdue = is_overdue(inst)
    late = days_late(inst.due_at, now) if overdue else 0
    if inst.status == "done" and inst.done_at is not None:
        late = days_late(inst.due_at, inst.done_at)
    nxt_id = next_member_after(inst)
    nxt = None
    if nxt_id is not None:
        nxt = next((e.user for e in job.rotation if e.user_id == nxt_id), None)
    is_owner = membership is not None and membership.role == "owner"
    return InstanceOut(
        instance_id=inst.instance_id,
        job_id=job.job_id,
        group_id=group.group_id,
        group_name=group.name,
        title=job.title,
        category=job.category.name if job.category else None,
        job_type=job.job_type,
        frequency=job.frequency,
        effort_rating=inst.effort_rating,
        due_at=inst.due_at,
        due_local=utc_to_local(inst.due_at, group.time_zone),
        status=inst.status,
        is_overdue=overdue,
        days_late=late,
        done_at=inst.done_at,
        assignee=brief(inst.assignee),
        turn_holder=brief(inst.turn_holder),
        next_member=brief(nxt),
        swapped_from=brief(inst.swapped_from),
        can_complete=inst.status == "assigned" and inst.assignee_id == viewer.user_id,
        can_edit=is_owner or job.created_by == viewer.user_id,
    )
