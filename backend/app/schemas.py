from datetime import date, datetime, time
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

Frequency = Literal["daily", "weekly", "monthly"]
JobType = Literal["one-time", "recurring"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- accounts ----------


class RegisterIn(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("first_name", "last_name")
    @classmethod
    def strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be empty")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(ORM):
    user_id: int
    email: str
    first_name: str
    last_name: str
    reminder_emails: bool
    digest_emails: bool


class UserBrief(ORM):
    user_id: int
    first_name: str
    last_name: str


class ProfileUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    email: EmailStr | None = None
    reminder_emails: bool | None = None
    digest_emails: bool | None = None


class CodeRequestIn(BaseModel):
    purpose: Literal["change_password", "delete_account"]


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)
    code: str = Field(min_length=6, max_length=6)


class DeleteAccountIn(BaseModel):
    password: str
    code: str = Field(min_length=6, max_length=6)


class ResetRequestIn(BaseModel):
    email: EmailStr


class ResetConfirmIn(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=8, max_length=128)


# ---------- groups ----------


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class GroupUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    ai_enabled: bool | None = None
    summary_email_enabled: bool | None = None


class JoinIn(BaseModel):
    invite_code: str


class MemberOut(BaseModel):
    user_id: int
    first_name: str
    last_name: str
    role: str
    joined_at: datetime
    effort_share: float = 0.0


class GroupSummaryOut(BaseModel):
    group_id: int
    name: str
    role: str
    member_count: int
    is_new: bool


class GroupOut(BaseModel):
    group_id: int
    name: str
    invite_code: str
    time_zone: str
    ai_enabled: bool
    summary_email_enabled: bool
    role: str
    members: list[MemberOut]
    recurring_job_count: int
    open_job_count: int


class TransferIn(BaseModel):
    user_id: int


class InviteIn(BaseModel):
    email: EmailStr


class InvitationOut(ORM):
    invitation_id: int
    email: str
    status: str
    sent_at: datetime
    expires_at: datetime
    invited_by: int


class AcceptInviteIn(BaseModel):
    token: str


# ---------- jobs ----------


class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    category: str | None = None
    effort_rating: int = Field(default=2, ge=1, le=5)
    job_type: JobType
    # one-time
    due_at: datetime | None = None  # in the group's local time
    assignee_id: int | None = None
    # recurring
    frequency: Frequency | None = None
    start_date: date | None = None
    due_time: time | None = None
    participant_ids: list[int] | None = None  # None = all current members

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title is required")
        return v

    @model_validator(mode="after")
    def check_type(self):
        if self.job_type == "one-time":
            if self.due_at is None:
                raise ValueError("due_at is required for a one-time job")
        else:
            if self.frequency is None or self.start_date is None or self.due_time is None:
                raise ValueError("frequency, start_date and due_time are required")
            if self.participant_ids is not None and len(self.participant_ids) == 0:
                raise ValueError("a recurring job needs at least one participant")
        return self


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    category: str | None = None
    clear_category: bool = False
    effort_rating: int | None = Field(default=None, ge=1, le=5)
    due_at: datetime | None = None  # one-time
    assignee_id: int | None = None  # one-time
    unassign: bool = False
    due_time: time | None = None  # recurring
    participant_ids: list[int] | None = None  # recurring


class JobOut(BaseModel):
    job_id: int
    group_id: int
    title: str
    description: str | None
    category: str | None
    effort_rating: int
    job_type: str
    frequency: str | None
    start_date: date | None
    due_time: time | None
    uses_all_members: bool
    created_by: int | None
    participants: list[UserBrief]


class InstanceOut(BaseModel):
    instance_id: int
    job_id: int
    group_id: int
    group_name: str
    title: str
    category: str | None
    job_type: str
    frequency: str | None
    effort_rating: int
    due_at: datetime  # UTC
    due_local: datetime  # group's local time
    status: str
    is_overdue: bool
    days_late: int
    done_at: datetime | None
    assignee: UserBrief | None
    turn_holder: UserBrief | None
    next_member: UserBrief | None
    swapped_from: UserBrief | None
    can_complete: bool
    can_edit: bool


class MyJobsOut(BaseModel):
    due_today: int
    due_this_week: int
    overdue: int
    done_this_month: int
    open_jobs: int
    overdue_items: list[InstanceOut]
    today_items: list[InstanceOut]
    later_items: list[InstanceOut]


# ---------- requests ----------


class RequestCreate(BaseModel):
    instance_id: int
    type: Literal["swap", "skip"]
    target_id: int | None = None  # None with swap = everyone
    return_instance_id: int | None = None
    message: str | None = Field(default=None, max_length=500)


class RequestRespond(BaseModel):
    return_instance_id: int | None = None


class RequestOut(BaseModel):
    request_id: int
    type: str
    status: str
    group_id: int
    group_name: str
    instance: InstanceOut
    return_instance: InstanceOut | None
    requester: UserBrief
    target: UserBrief | None
    sent_to_everyone: bool
    message: str | None
    created_at: datetime
    resolved_at: datetime | None
    share_now: float | None = None
    share_after: float | None = None


# ---------- history & stats ----------


class HistoryOut(BaseModel):
    history_id: int
    instance_id: int
    title: str
    category: str | None
    member: UserBrief | None
    swapped_from: UserBrief | None
    outcome: str
    recorded_at: datetime
    effort_rating: int
    is_late: bool
    days_late: int


class HistoryPage(BaseModel):
    items: list[HistoryOut]
    next_offset: int | None


class MemberStat(BaseModel):
    user_id: int
    name: str
    effort_points: int
    completed: int
    share: float


class StatsOut(BaseModel):
    period_start: date
    period_end: date
    due: int
    completed: int
    on_time_rate: float | None
    completed_late: int
    swaps: int
    skips: int
    my_share: float
    fair_share: float
    members: list[MemberStat]
    my_categories: dict[str, int]


# ---------- AI ----------


class QuickAddIn(BaseModel):
    group_id: int
    text: str = Field(min_length=3, max_length=1000)


class AIDraft(BaseModel):
    """The JSON schema the LLM output must pass (FR-36, Section 5.2)."""

    title: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    job_type: JobType
    frequency: Frequency | None = None
    due_date: date | None = None
    due_time: time | None = None
    category: str | None = None
    effort_rating: int = Field(ge=1, le=5)
    uses_all_members: bool = True


class QuickAddOut(BaseModel):
    ok: bool
    draft: AIDraft | None = None
    fallback_description: str | None = None
    message: str | None = None


class NewJobsIn(BaseModel):
    group_id: int
    # Titles already shown to the user, so asking again gives other ideas.
    exclude: list[Annotated[str, Field(max_length=120)]] = Field(default=[], max_length=50)


class JobIdea(BaseModel):
    reason: str = Field(min_length=1, max_length=300)
    draft: AIDraft  # without a date; the user picks one in the form


class NewJobsOut(BaseModel):
    ok: bool
    ideas: list[JobIdea] = []
    message: str | None = None


class SuggestIn(BaseModel):
    group_id: int
    title: str = Field(min_length=1, max_length=120)
    description: str | None = None


class SuggestOut(BaseModel):
    category: str | None
    effort_rating: int
    from_ai: bool


class WeeklySummaryOut(BaseModel):
    group_id: int
    group_name: str
    week_start: date
    summary_text: str | None
    ai_generated: bool
    metrics: dict
