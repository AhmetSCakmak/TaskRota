"""Database tables. They follow the ER model in Section 5.1 of the requirements analysis.

All datetimes are stored as naive UTC. Dates and due times of recurring jobs are in the
group's time zone and are converted to UTC when an instance's ``due_at`` is calculated.
"""

from datetime import date, datetime, time

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.timeutil import utcnow


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    reminder_emails: Mapped[bool] = mapped_column(Boolean, default=True)
    digest_emails: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    # Raised on every password change or reset; log-in tokens carry it, so older tokens stop
    # working everywhere (all other sessions are logged out).
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    memberships: Mapped[list["Membership"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Group(Base):
    __tablename__ = "groups"

    group_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    invite_code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    time_zone: Mapped[str] = mapped_column(String(64), default="Europe/Istanbul")
    ai_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    summary_email_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    memberships: Mapped[list["Membership"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
        order_by="[Membership.joined_at, Membership.membership_id]",
    )
    jobs: Mapped[list["Job"]] = relationship(back_populates="group", cascade="all, delete-orphan")
    invitations: Mapped[list["Invitation"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )
    summaries: Mapped[list["WeeklySummary"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (UniqueConstraint("group_id", "user_id"),)

    membership_id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.group_id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(10), default="member")  # owner | member
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    group: Mapped[Group] = relationship(back_populates="memberships")
    user: Mapped[User] = relationship(back_populates="memberships")


class Invitation(Base):
    __tablename__ = "invitations"

    invitation_id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.group_id", ondelete="CASCADE"))
    invited_by: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    email: Mapped[str] = mapped_column(String(254))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(10), default="pending")
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)

    group: Mapped[Group] = relationship(back_populates="invitations")
    inviter: Mapped[User] = relationship()


class Category(Base):
    __tablename__ = "categories"

    category_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True)


class Job(Base):
    __tablename__ = "jobs"

    job_id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.group_id", ondelete="CASCADE"))
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.category_id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    effort_rating: Mapped[int] = mapped_column(Integer, default=2)
    job_type: Mapped[str] = mapped_column(String(10))  # one-time | recurring
    frequency: Mapped[str | None] = mapped_column(String(10), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    uses_all_members: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    group: Mapped[Group] = relationship(back_populates="jobs")
    category: Mapped[Category | None] = relationship()
    creator: Mapped[User | None] = relationship()
    rotation: Mapped[list["RotationEntry"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
        order_by="[RotationEntry.joined_at, RotationEntry.rotation_entry_id]",
    )
    instances: Mapped[list["JobInstance"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class RotationEntry(Base):
    __tablename__ = "rotation_entries"
    __table_args__ = (UniqueConstraint("job_id", "user_id"),)

    rotation_entry_id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.job_id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    job: Mapped[Job] = relationship(back_populates="rotation")
    user: Mapped[User] = relationship()


class JobInstance(Base):
    __tablename__ = "job_instances"
    __table_args__ = (UniqueConstraint("job_id", "period_start"),)

    instance_id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.job_id", ondelete="CASCADE"))
    turn_holder_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    assignee_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    effort_rating: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(12))  # unassigned | assigned | done
    done_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # True once a swap or skip changed the assignee, so re-planning leaves the instance alone.
    reassigned: Mapped[bool] = mapped_column(Boolean, default=False)
    # Kept for a "swapped from" label when the instance is completed.
    swapped_from_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )

    job: Mapped[Job] = relationship(back_populates="instances")
    assignee: Mapped[User | None] = relationship(foreign_keys=[assignee_id])
    turn_holder: Mapped[User | None] = relationship(foreign_keys=[turn_holder_id])
    swapped_from: Mapped[User | None] = relationship(foreign_keys=[swapped_from_id])
    history: Mapped[list["HistoryEntry"]] = relationship(
        back_populates="instance", cascade="all, delete-orphan"
    )


class HistoryEntry(Base):
    __tablename__ = "history_entries"

    history_id: Mapped[int] = mapped_column(primary_key=True)
    instance_id: Mapped[int] = mapped_column(
        ForeignKey("job_instances.instance_id", ondelete="CASCADE")
    )
    member_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    swapped_from_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    outcome: Mapped[str] = mapped_column(String(10))  # completed | skipped
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    effort_rating: Mapped[int] = mapped_column(Integer)
    days_late: Mapped[int] = mapped_column(Integer, default=0)
    is_late: Mapped[bool] = mapped_column(Boolean, default=False)

    instance: Mapped[JobInstance] = relationship(back_populates="history")
    member: Mapped[User | None] = relationship(foreign_keys=[member_id])
    swapped_from: Mapped[User | None] = relationship(foreign_keys=[swapped_from_id])


class Request(Base):
    __tablename__ = "requests"

    request_id: Mapped[int] = mapped_column(primary_key=True)
    instance_id: Mapped[int] = mapped_column(
        ForeignKey("job_instances.instance_id", ondelete="CASCADE")
    )
    return_instance_id: Mapped[int | None] = mapped_column(
        ForeignKey("job_instances.instance_id", ondelete="SET NULL"), nullable=True
    )
    requester_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    target_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    type: Mapped[str] = mapped_column(String(5))  # swap | skip
    sent_to_everyone: Mapped[bool] = mapped_column(Boolean, default=False)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(10), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    instance: Mapped[JobInstance] = relationship(foreign_keys=[instance_id])
    return_instance: Mapped[JobInstance | None] = relationship(foreign_keys=[return_instance_id])
    requester: Mapped[User] = relationship(foreign_keys=[requester_id])
    target: Mapped[User | None] = relationship(foreign_keys=[target_id])


class Reminder(Base):
    __tablename__ = "reminders"
    __table_args__ = (UniqueConstraint("instance_id", "kind"),)

    reminder_id: Mapped[int] = mapped_column(primary_key=True)
    instance_id: Mapped[int] = mapped_column(
        ForeignKey("job_instances.instance_id", ondelete="CASCADE")
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(10))  # due_soon | overdue
    status: Mapped[str] = mapped_column(String(10), default="pending")  # pending|sent|failed
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class WeeklySummary(Base):
    __tablename__ = "weekly_summaries"
    __table_args__ = (UniqueConstraint("group_id", "week_start"),)

    summary_id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.group_id", ondelete="CASCADE"))
    week_start: Mapped[date] = mapped_column(Date)
    summary_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    metrics: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    digest_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    group: Mapped[Group] = relationship(back_populates="summaries")


class EmailCode(Base):
    """A 6-digit code sent by e-mail to confirm a password change, a password reset or the
    deletion of an account. Only a keyed hash of the code is stored."""

    __tablename__ = "email_codes"

    code_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    purpose: Mapped[str] = mapped_column(
        String(20)
    )  # change_password|reset_password|delete_account
    code_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


DEFAULT_CATEGORIES = ["Cleaning", "Kitchen", "Waste", "Laundry", "Shopping", "Admin", "Other"]
