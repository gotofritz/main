"""Verify a kata: each step's tests against its reference, in a scratch folder.

The only code miyagi runs. It never touches the workspace or the history.
"""

import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from miyagi import MiyagiError
from miyagi.instance import REFERENCE, Kata
from miyagi.services import Ctx

TIMEOUT_S = 120


@dataclass(frozen=True)
class StepResult:
    """How a step's reference did against its tests."""

    index: int
    slug: str
    passed: bool
    output: str


def verify(ctx: Ctx, address: str, *, timeout_s: float = TIMEOUT_S) -> list[StepResult]:
    """Run the test command for every step, with that step's and earlier references in place."""
    kata = ctx.kata(address)
    if not kata.test_command:
        raise MiyagiError(f"{kata.address} has no test command; set test_command in kata.toml")
    return [_verify_step(kata, step.index, timeout_s=timeout_s) for step in kata.steps]


def _verify_step(kata: Kata, index: int, *, timeout_s: float) -> StepResult:
    step = kata.steps[index - 1]
    if not step.reference_files():
        return StepResult(index, step.slug, passed=False, output="no reference implementation")
    with tempfile.TemporaryDirectory(prefix="miyagi-verify-") as scratch:
        for earlier in kata.steps[:index]:
            shutil.copytree(
                earlier.path, scratch, ignore=shutil.ignore_patterns(REFERENCE), dirs_exist_ok=True
            )
            if (earlier.path / REFERENCE).is_dir():
                shutil.copytree(earlier.path / REFERENCE, scratch, dirs_exist_ok=True)
        try:
            done = subprocess.run(  # the user's own kata, on their request: trusted
                kata.test_command,
                shell=True,
                cwd=Path(scratch),
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return StepResult(
                index, step.slug, passed=False, output=f"timed out after {timeout_s:g} s"
            )
    return StepResult(
        index, step.slug, passed=done.returncode == 0, output=done.stdout + done.stderr
    )
