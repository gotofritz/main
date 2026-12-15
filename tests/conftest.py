"""Shared fixtures: an instance in a temporary folder and a fixed clock."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

import pytest

from miyagi.clock import FixedClock
from miyagi.instance import Instance, init_instance
from miyagi.services import Ctx, open_ctx


def write_kata(
    instance: Instance,
    address: str,
    *,
    kata_id: str,
    steps: tuple[str, ...] = ("01-start",),
    title: str = "A kata",
) -> Path:
    """Write a kata by hand, the way a user would."""
    path = instance.katas_dir / address
    (path / "steps").mkdir(parents=True)
    (path / "kata.toml").write_text(
        f'id = "{kata_id}"\ntitle = "{title}"\ndescription = "About it"\n'
        'language = "python"\ntest_command = "pytest"\n'
    )
    for step in steps:
        (path / "steps" / step).mkdir()
        (path / "steps" / step / "PROMPT.md").write_text(f"# {step}\n")
    return path


def write_prompts(step: Path, *slugs: str) -> list[Path]:
    """Turn a step into one made of prompts `01-<slug>`, `02-<slug>`, … with tests and references."""
    (step / "PROMPT.md").unlink(missing_ok=True)
    folders = []
    for n, slug in enumerate(slugs, start=1):
        folder = step / "prompts" / f"{n:02d}-{slug}"
        (folder / ".reference").mkdir(parents=True)
        (folder / "PROMPT.md").write_text(f"# {slug}\n")
        (folder / f"test_{n}.py").write_text(f"# test {slug}\n")
        (folder / ".reference" / "solution.py").write_text(f"# after {slug}\n")
        folders.append(folder)
    return folders


@pytest.fixture
def instance(tmp_path: Path) -> Instance:
    """Instance."""
    return init_instance(tmp_path / "my-katas")


@pytest.fixture
def make_kata(instance: Instance) -> Callable[..., Path]:
    """`make_kata("python/fizzbuzz", kata_id=...)` writes a kata into `instance`."""
    return partial(write_kata, instance)


@pytest.fixture
def make_prompts() -> Callable[..., list[Path]]:
    """`make_prompts(step_path, "pool", "thread-local")` gives a step prompt folders."""
    return write_prompts


@pytest.fixture
def clock() -> FixedClock:
    """Clock."""
    return FixedClock(datetime(2026, 12, 1, 12, 0, tzinfo=UTC))


@pytest.fixture
def ctx(instance: Instance, clock: FixedClock) -> Iterator[Ctx]:
    """Ctx."""
    context = open_ctx(instance, clock)
    yield context
    context.conn.close()
