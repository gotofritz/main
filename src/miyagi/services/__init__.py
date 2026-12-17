"""The rules: catalogue, sessions, log and schedule, over one `Ctx`."""

import sqlite3
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from miyagi import MiyagiError, store
from miyagi.clock import Clock, to_text
from miyagi.instance import Instance, Kata, load_katas, parse_address

# Best to worst.
OUTCOMES = ("easy", "normal", "hard", "wrong")

# Runs a test command in a folder; its exit status.
type TestRunner = Callable[[str, Path], int]


def run_in_folder(command: str, cwd: Path) -> int:
    """Run the practiser's test command in their workspace, output to the terminal."""
    # The user's own kata and work, on their request: trusted, and a shell command by design.
    return subprocess.run(command, shell=True, cwd=cwd, check=False).returncode


@dataclass
class Ctx:
    """What every service works on: an instance, its database, and the time."""

    instance: Instance
    conn: sqlite3.Connection
    clock: Clock
    run_tests: TestRunner = run_in_folder
    warnings: list[str] = field(default_factory=list)

    def now_text(self) -> str:
        """Now, in the store's form."""
        return to_text(self.clock.now())

    def katas(self) -> list[Kata]:
        """The valid katas, recorded in the database; the invalid ones become warnings."""
        katas, problems = load_katas(self.instance)
        store.sync_katas(
            self.conn, katas=[(k.id, k.address, k.title) for k in katas], now=self.now_text()
        )
        self.warnings = [
            f"skipping {p.path.relative_to(self.instance.root)}: {p.message}" for p in problems
        ]
        return katas

    def kata(self, address: str) -> Kata:
        """The valid kata at `address`."""
        skillset, name = parse_address(address)
        for kata in self.katas():
            if (kata.skillset, kata.name) == (skillset, name):
                return kata
        raise MiyagiError(f"no kata {skillset}/{name}; `miyagi source-check` lists invalid ones")


def open_ctx(instance: Instance, clock: Clock, *, run_tests: TestRunner | None = None) -> Ctx:
    """Open the instance's database."""
    return Ctx(
        instance=instance,
        conn=store.connect(instance.db_path),
        clock=clock,
        run_tests=run_tests or run_in_folder,
    )


def check_outcome(outcome: str) -> None:
    """Refuse anything but the four outcomes."""
    if outcome not in OUTCOMES:
        raise MiyagiError(f"invalid outcome {outcome!r}: use one of {', '.join(OUTCOMES)}")


def worst(outcomes: list[str]) -> str:
    """The worst of some outcomes."""
    return max(outcomes, key=OUTCOMES.index)
