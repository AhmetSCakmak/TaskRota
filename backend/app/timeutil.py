"""Time helpers. The database stores naive UTC datetimes.

``utcnow`` can be frozen in tests with ``freeze``, so time-dependent rules (overdue, reminders,
expiry, planning horizon) are testable without waiting.
"""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

_frozen: datetime | None = None


def utcnow() -> datetime:
    if _frozen is not None:
        return _frozen
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)


def freeze(value: datetime | None) -> None:
    global _frozen
    _frozen = value


def local_to_utc(day: date, at: time, tz: str) -> datetime:
    local = datetime.combine(day, at, tzinfo=ZoneInfo(tz))
    return local.astimezone(UTC).replace(tzinfo=None)


def utc_to_local(value: datetime, tz: str) -> datetime:
    return value.replace(tzinfo=UTC).astimezone(ZoneInfo(tz)).replace(tzinfo=None)


def local_today(tz: str) -> date:
    return utc_to_local(utcnow(), tz).date()


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def month_start(day: date) -> date:
    return day.replace(day=1)


def add_months(day: date, months: int) -> date:
    """Add months, keeping the day of month where possible (31 Jan + 1 month = 28/29 Feb)."""
    import calendar

    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def days_late(due_at: datetime, done_at: datetime) -> int:
    """Whole days late, counting a part day as one (1 minute late = 1 day late)."""
    if done_at <= due_at:
        return 0
    seconds = (done_at - due_at).total_seconds()
    return int(-(-seconds // 86400))
