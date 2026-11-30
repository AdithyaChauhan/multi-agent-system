"""One clock for every date the app shows or compares (Phase 6).

`APP_TODAY` (YYYY-MM-DD) freezes it. Every eval mode and the tests set it: dates appear in reply text,
and the router reads the last four messages, so a moving clock would stop the recordings matching the
next day (ADR 0018). The store is in India, so "today" is the date in India.
"""

import os
from datetime import date, datetime, time, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def now() -> datetime:
    fixed = os.getenv("APP_TODAY")
    if fixed:
        return datetime.combine(date.fromisoformat(fixed), time(12), tzinfo=IST)
    return datetime.now(IST)


def today() -> date:
    return now().date()


def local_date(moment) -> date | None:
    """The date in India of a stored timestamp (naive ones are UTC, as Postgres and SQLite give them)."""
    if moment is None:
        return None
    if isinstance(moment, str):
        moment = datetime.fromisoformat(moment)
    if not isinstance(moment, datetime):
        return moment
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(IST).date()


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def day_text(d: date) -> str:
    """'4 Dec 2026': unambiguous, and the same on every machine (strftime's %b follows the locale)."""
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"
