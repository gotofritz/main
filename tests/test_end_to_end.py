"""Whole flows through the CLI: practice, authoring, and the web app finishing a CLI attempt."""

import json
from collections.abc import Callable
from pathlib import Path

import httpx2
import pytest
from fakes import FakeTests
from starlette.testclient import TestClient

from miyagi import cli
from miyagi.clock import FixedClock
from miyagi.instance import Instance
from miyagi.web import create_app


def test_full_flow(tmp_path: Path, clock: FixedClock, capsys: pytest.CaptureFixture[str]) -> None:
    """Init, new, step add, start, pause, park, start, done per step, next, log, stats, mv, rm."""
    root = tmp_path / "my-katas"

    def miyagi(*args: str, code: int = 0) -> str:
        assert cli.main(["--root", str(root), *args], clock=clock, run_tests=FakeTests()) == code
        return capsys.readouterr().out

    assert cli.main(["init", str(root)]) == 0
    miyagi(
        "new",
        "python/fizzbuzz",
        "--language",
        "python",
        "--test-command",
        "pytest",
        "--description",
        "Classic warm-up",
    )
    miyagi("step", "add", "python/fizzbuzz", "evaluate")
    miyagi("start", "python/fizzbuzz", code=1)  # no prompts yet
    steps = root / "katas" / "python" / "fizzbuzz" / "steps"
    miyagi("prompt", "add", "python/fizzbuzz", "1", "fizz")
    miyagi("prompt", "add", "python/fizzbuzz", "2", "evaluate")
    (steps / "01-start/prompts/01-fizz/PROMPT.md").write_text("# Fizz Buzz\n\nClassic warm-up\n")
    assert "python/fizzbuzz: never practised" in miyagi("next")

    assert "Classic warm-up" in miyagi("start", "python/fizzbuzz", "--timebox", "10m")
    clock.advance(minutes=5)
    miyagi("pause")
    clock.advance(minutes=30)
    miyagi("park")
    clock.advance(hours=12)
    assert "Continuing" in miyagi("start", "python/fizzbuzz")
    clock.advance(minutes=5)
    assert "step 2/2 next" in miyagi("done", "normal")
    miyagi("start", "python/fizzbuzz")
    clock.advance(minutes=20)
    assert "run complete: hard" in miyagi("done", "hard", "--note", "slow")

    assert "Nothing to practise now" in miyagi("next")
    history = miyagi("log")
    assert "30m  hard" in history
    assert "slow" in history
    assert "1 run" in miyagi("stats")

    miyagi("mv", "python/fizzbuzz", "rust/fizzbuzz")
    assert "box 1" in miyagi("show", "rust/fizzbuzz")
    miyagi("rm", "rust/fizzbuzz", "--yes")
    assert "rust/fizzbuzz (deleted)" in miyagi("log", "rust/fizzbuzz")


def test_cli_start_web_finish(
    instance: Instance,
    make_kata: Callable[..., Path],
    clock: FixedClock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """An attempt started in the CLI is finished through the web app."""
    make_kata("python/fizzbuzz", kata_id="k1")
    cli.main(
        ["--root", str(instance.root), "start", "python/fizzbuzz"],
        clock=clock,
        run_tests=FakeTests(),
    )
    clock.advance(minutes=7)

    TestClient(create_app(instance, clock=clock, run_tests=FakeTests())).post(
        "/done", data={"outcome": "hard"}
    )
    capsys.readouterr()
    cli.main(["--root", str(instance.root), "log"], clock=clock, run_tests=FakeTests())

    assert "7m  hard" in capsys.readouterr().out


def test_a_step_of_three_prompts(
    instance: Instance,
    make_kata: Callable[..., Path],
    make_prompts: Callable[..., list[Path]],
    clock: FixedClock,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Start, advance, park, start at the same prompt, advance, done."""
    path = make_kata("python/concurrency", kata_id="k1", steps=("01-threads",))
    make_prompts(path / "steps/01-threads", "pool", "local", "workers")
    work = instance.root / "work/python/concurrency"

    def miyagi(*args: str) -> str:
        assert (
            cli.main(["--root", str(instance.root), *args], clock=clock, run_tests=FakeTests()) == 0
        )
        return capsys.readouterr().out

    assert "# pool" in miyagi("start", "python/concurrency")
    (work / "mine.py").write_text("my work")
    clock.advance(minutes=8)
    assert "prompt 2/3" in miyagi("advance")
    clock.advance(minutes=4)
    miyagi("park")
    clock.advance(hours=20)
    continued = miyagi("start", "python/concurrency")
    assert "prompt 2/3" in continued
    assert "# local" in continued
    clock.advance(minutes=6)
    assert "prompt 3/3" in miyagi("advance")
    assert (work / "mine.py").read_text() == "my work"
    assert sorted(p.name for p in work.glob("test_*.py")) == ["test_1.py", "test_2.py", "test_3.py"]
    clock.advance(minutes=2)
    assert "run complete: normal" in miyagi("done", "normal")

    history = miyagi("log")
    assert "20m  normal" in history
    assert "prompts" not in history


def test_author_two_prompts_then_practise(
    tmp_path: Path, clock: FixedClock, capsys: pytest.CaptureFixture[str]
) -> None:
    """New kata, add two prompts, write solutions and notes, complete, verify, practise."""
    root = tmp_path / "my-katas"

    def answer_for(slug: str) -> dict[str, object]:
        return {  # every request gets all four parts; each takes the one it asked for
            "brief": f"- print {slug}",
            "prompt": f"# {slug}\n\nPrint `{slug}`.\n",
            "tests": [{"path": f"test_{slug}.sh", "contents": f"sh {slug}.sh | grep -qx {slug}\n"}],
            "implementation": [{"path": f"{slug}.sh", "contents": f"# print {slug}\n"}],
        }

    def server(request: httpx2.Request) -> httpx2.Response:
        slug = "reset" if "- print reset" in request.content.decode() else "pool"
        content = json.dumps(answer_for(slug))
        return httpx2.Response(200, json={"choices": [{"message": {"content": content}}]})

    def miyagi(*args: str) -> str:
        code = cli.main(
            ["--root", str(root), *args],
            clock=clock,
            transport=httpx2.MockTransport(server),
            run_tests=FakeTests(),
        )
        out, err = capsys.readouterr()
        assert code == 0, err
        return out

    cli.main(["init", str(root)])
    (root / ".miyagi" / "settings.toml").write_text(
        '[complete]\nkind = "openai-compatible"\nmodel = "local"\n'
        'base_url = "http://127.0.0.1:8080/v1"\n'
    )
    miyagi(
        "new",
        "sh/workers",
        "--language",
        "bash",
        "--test-command",
        "for t in test_*.sh; do sh $t || exit 1; done",
    )
    step = root / "katas" / "sh" / "workers" / "steps" / "01-start"
    miyagi("prompt", "add", "sh/workers", "1", "pool")
    miyagi("prompt", "add", "sh/workers", "1", "reset")
    for n, slug in ((1, "pool"), (2, "reset")):
        folder = step / "prompts" / f"0{n}-{slug}"
        (folder / "PROMPT.md").write_text(f"- print {slug}\n")
        (folder / ".reference" / f"{slug}.sh").write_text(f"echo {slug}\n")
        assert "fail with the stubs" in miyagi("prompt", "complete", "sh/workers", "1", str(n))

    assert "All katas are valid" in miyagi("source-check")
    assert (
        miyagi("source-verify", "sh/workers")
        == "step 1 start/pool: pass\nstep 1 start/reset: pass\n"
    )
    assert "Print `pool`." in miyagi("start", "sh/workers")
    work = root / "work" / "sh" / "workers"
    assert (work / "pool.sh").read_text() == "# print pool\n"
    assert "Print `reset`." in miyagi("advance")
    assert sorted(p.name for p in work.iterdir()) == [
        "PROMPT.md",
        "pool.sh",
        "reset.sh",
        "test_pool.sh",
        "test_reset.sh",
    ]
