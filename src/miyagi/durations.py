"""Durations as the user types them (`25m`, `1h30m`, `90s`, `25`) and as shown."""

import re

from miyagi import MiyagiError

DURATION_RE = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?")


def parse_duration(text: str) -> int:
    """Seconds in `text`; a bare number is minutes."""
    text = text.strip().lower()
    match = DURATION_RE.fullmatch(text)
    if text.isdigit():
        seconds = int(text) * 60
    elif text and match:
        hours, minutes, secs = (int(g or 0) for g in match.groups())
        seconds = hours * 3600 + minutes * 60 + secs
    else:
        seconds = 0
    if seconds <= 0:
        raise MiyagiError(f"invalid duration {text!r}: use 25m, 1h30m, 90s or bare minutes")
    return seconds


def format_duration(seconds: int) -> str:
    """`1h30m`, `35m10s`, `45s`."""
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    text = ""
    if hours:
        text += f"{hours}h{minutes}m"
    elif minutes:
        text += f"{minutes}m"
    if secs or not text:
        text += f"{secs}s"
    return text
