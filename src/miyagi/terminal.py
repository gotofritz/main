"""The terminal miyagi runs in, and what it can ask of it: cmux, or nothing.

Only this module knows about cmux. `detect()` picks the terminal from the
environment; callers use the `Terminal` they get and never branch on which
one it is. Every action returns None on success or a one-line reason it
failed, and never raises, so a terminal can never break a command.
"""

import shlex
import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Protocol

TIMEOUT_S = 5
STATUS_KEY = "miyagi"

type Runner = Callable[[list[str]], subprocess.CompletedProcess[str]]


class Terminal(Protocol):
    """What miyagi can ask of the terminal it runs in."""

    name: str | None

    def open_pane(self, folder: Path, *, direction: str = "down") -> str | None:
        """Open a pane in `folder`, below by default."""
        ...

    def send(self, text: str) -> str | None:
        """Type `text` into the focused terminal."""
        ...

    def notify(self, *, title: str, body: str) -> str | None:
        """Show a notification."""
        ...

    def set_status(self, text: str) -> str | None:
        """Show `text` as miyagi's status."""
        ...

    def clear_status(self) -> str | None:
        """Remove miyagi's status."""
        ...


class Plain:
    """A terminal miyagi knows nothing about: every action does nothing."""

    name: str | None = None

    def open_pane(self, folder: Path, *, direction: str = "down") -> str | None:
        """Nothing to open."""
        del folder, direction
        return None

    def send(self, text: str) -> str | None:
        """Nothing to send to."""
        del text
        return None

    def notify(self, *, title: str, body: str) -> str | None:
        """Nowhere to notify."""
        del title, body
        return None

    def set_status(self, text: str) -> str | None:
        """No status line."""
        del text
        return None

    def clear_status(self) -> str | None:
        """No status line."""
        return None


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, timeout=TIMEOUT_S, check=False)


class Cmux:
    """cmux, through its `cmux` command."""

    name: str | None = "cmux"

    def __init__(self, run: Runner = _run) -> None:
        self._run = run

    def open_pane(self, folder: Path, *, direction: str = "down") -> str | None:
        """A new pane in `folder`."""
        command = f"cd {shlex.quote(str(folder))}"
        return self._cmux("new-pane", "--direction", direction, "--command", command)

    def send(self, text: str) -> str | None:
        """Type `text` into the focused terminal."""
        return self._cmux("send", text)

    def notify(self, *, title: str, body: str) -> str | None:
        """A cmux notification."""
        return self._cmux("notify", "--title", title, "--body", body)

    def set_status(self, text: str) -> str | None:
        """Set miyagi's entry in the sidebar."""
        return self._cmux("set-status", STATUS_KEY, text)

    def clear_status(self) -> str | None:
        """Remove miyagi's sidebar entry."""
        return self._cmux("clear-status", STATUS_KEY)

    def _cmux(self, *args: str) -> str | None:
        try:
            done = self._run(["cmux", *args])
        except FileNotFoundError:
            return "`cmux` was not found"
        except subprocess.TimeoutExpired:
            return f"`cmux` took more than {TIMEOUT_S} s"
        if done.returncode != 0:
            detail = (done.stderr or done.stdout or f"exit status {done.returncode}").strip()
            return f"`cmux {args[0]}` failed: {detail.splitlines()[0]}"
        return None


def detect(env: Mapping[str, str]) -> Terminal:
    """The cmux terminal when `CMUX_WORKSPACE_ID` is set, unless `MIYAGI_TERMINAL=none`."""
    if env.get("MIYAGI_TERMINAL") == "none" or not env.get("CMUX_WORKSPACE_ID"):
        return Plain()
    return Cmux()
