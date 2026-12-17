"""Verify a kata: each prompt's tests against its reference, in a scratch folder.

The only code miyagi runs. It never touches the workspace or the history.
"""

import shlex
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from miyagi import MiyagiError
from miyagi.instance import NOT_COPIED, REFERENCE, Kata, Prompt, Step
from miyagi.services import Ctx
from miyagi.services.stubs import script_dependencies

TIMEOUT_S = 120


@dataclass(frozen=True)
class StepResult:
    """How a step's reference did against its tests."""

    index: int
    slug: str
    passed: bool
    output: str


def verify(ctx: Ctx, address: str, *, timeout_s: float = TIMEOUT_S) -> list[StepResult]:
    """Run the test command for every prompt, with its and earlier references in place."""
    kata = ctx.kata(address)
    if not kata.test_command:
        raise MiyagiError(f"{kata.address} has no test command; set test_command in kata.toml")
    return [
        run_prompt(kata, step, prompt, timeout_s=timeout_s)
        for step in kata.steps
        for prompt in step.prompts
    ]


def prompt_test_command(kata: Kata, step: Step, prompt: Prompt) -> str:
    """The kata's test command; a Python `pytest …` runs through uv with what references need.

    The dependencies are those in the PEP 723 blocks of this prompt's references
    and every earlier one, so a reference runnable with `uv run` is testable too.
    """
    command = kata.test_command
    if kata.language.lower() != "python" or command.split()[:1] != ["pytest"]:
        return command
    needed: list[str] = []
    for done in _prompts_up_to(kata, step, prompt):
        for name, text in done.reference_files():
            if name.endswith(".py"):
                needed += [d for d in script_dependencies(text) if d not in needed]
    if not needed:
        return command
    withs = " ".join(f"--with {shlex.quote(d)}" for d in ["pytest", *needed])
    return f"uv run {withs} {command}"


def _prompts_up_to(kata: Kata, step: Step, prompt: Prompt) -> list[Prompt]:
    """Every prompt of the kata up to and including `prompt`, in order."""
    found: list[Prompt] = []
    for earlier in kata.steps[: step.index]:
        last = prompt.index if earlier.index == step.index else len(earlier.prompts)
        found += earlier.prompts[:last]
    return found


def run_prompt(
    kata: Kata, step: Step, prompt: Prompt, *, timeout_s: float, with_reference: bool = True
) -> StepResult:
    """Run the prompt's tests with its and earlier references, or with its own files only."""
    slug = f"{step.slug}/{prompt.slug}"
    if with_reference and not prompt.reference_files():
        return StepResult(step.index, slug, passed=False, output="no reference implementation")
    skip = shutil.ignore_patterns(*NOT_COPIED)
    with tempfile.TemporaryDirectory(prefix="miyagi-verify-") as scratch:
        for earlier in kata.steps[: step.index]:
            shutil.copytree(earlier.path, scratch, ignore=skip, dirs_exist_ok=True)
            last = prompt.index if earlier.index == step.index else len(earlier.prompts)
            for done_prompt in earlier.prompts[:last]:
                shutil.copytree(done_prompt.path, scratch, ignore=skip, dirs_exist_ok=True)
                if done_prompt == prompt and not with_reference:
                    continue
                if (done_prompt.path / REFERENCE).is_dir():
                    shutil.copytree(done_prompt.path / REFERENCE, scratch, dirs_exist_ok=True)
        try:
            done = subprocess.run(  # the user's own kata, on their request: trusted
                prompt_test_command(kata, step, prompt),
                shell=True,
                cwd=Path(scratch),
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return StepResult(
                step.index, slug, passed=False, output=f"timed out after {timeout_s:g} s"
            )
    return StepResult(
        step.index, slug, passed=done.returncode == 0, output=done.stdout + done.stderr
    )
