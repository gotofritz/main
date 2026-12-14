"""Injected time: services ask a Clock, tests hand them a FixedClock.

Times are stored as UTC ISO 8601 text to the second, and shown in local time.
"""

from datetime import UTC, datetime, timedelta, tzinfo
from typing import Protocol


class Clock(Protocol):
    """Something that tells the time, in UTC."""

    def now(self) -> datetime:
        """The current time, aware, in UTC."""
        ...


class SystemClock:
    """The machine's clock."""

    def now(self) -> datetime:
        """The machine's time, to the second."""
        return datetime.now(UTC).replace(microsecond=0)


class FixedClock:
    """A clock that only moves when told to."""

    def __init__(self, start: datetime) -> None:
        self._now = start.astimezone(UTC).replace(microsecond=0)

    def now(self) -> datetime:
        """The time the clock was set to."""
        return self._now

    def advance(self, *, days: int = 0, hours: int = 0, minutes: int = 0, seconds: int = 0) -> None:
        """Move the clock forward."""
        self._now += timedelta(days=days, hours=hours, minutes=minutes, seconds=seconds)


def to_text(when: datetime) -> str:
    """Store form: UTC, to the second."""
    return when.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_text(text: str) -> datetime:
    """Read the store form back."""
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def local(when: datetime, *, tz: tzinfo | None = None) -> datetime:
    """`when` in the machine's time zone, or in `tz`."""
    return when.astimezone(tz)
