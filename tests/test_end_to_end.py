"""Whole flows through the CLI: practice, generation, and the web app finishing a CLI attempt."""

import json
from collections.abc import Callable
from pathlib import Path

import httpx2
import pytest
from starlette.testclient import TestClient

from miyagi import cli
from miyagi.clock import FixedClock
from miyagi.instance import Instance
from miyagi.web import create_app


def test_full_flow(tmp_path: Path, clock: FixedClock, capsys: pytest.CaptureFixture[str]) -> None:
    """Init, new, step add, start, pause, park, start, done per step, next, log, stats, mv, rm."""
    root = tmp_path / "my-katas"

    def miyagi(*args: str, code: int = 0) -> str:
        assert cli.main(["--root", str(root), *args], clock=clock) == code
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
    cli.main(["--root", str(instance.root), "start", "python/fizzbuzz"], clock=clock)
    clock.advance(minutes=7)

    TestClient(create_app(instance, clock=clock)).post("/done", data={"outcome": "hard"})
    capsys.readouterr()
    cli.main(["--root", str(instance.root), "log"], clock=clock)

    assert "7m  hard" in capsys.readouterr().out


def test_generate_check_verify_accept_next(
    tmp_path: Path, clock: FixedClock, capsys: pytest.CaptureFixture[str]
) -> None:
    """A generated draft is checked, verified and accepted, then offered by next."""
    root = tmp_path / "my-katas"
    answer = {
        "title": "Counter",
        "description": "A closure that counts.",
        "test_command": "sh test.sh",
        "steps": [
            {
                "slug": slug,
                "prompt": f"# {slug}\n",
                "files": [
                    {"path": "counter.txt", "role": "starter", "contents": "todo\n"},
                    {
                        "path": "test.sh",
                        "role": "test",
                        "contents": f"grep -x {word} counter.txt\n",
                    },
                    {"path": "counter.txt", "role": "reference", "contents": f"{word}\n"},
                ],
            }
            for slug, word in (("count", "1"), ("reset", "0"))
        ],
    }

    def server(_: httpx2.Request) -> httpx2.Response:
        content = json.dumps(answer)
        return httpx2.Response(200, json={"choices": [{"message": {"content": content}}]})

    def miyagi(*args: str, code: int = 0) -> str:
        assert (
            cli.main(
                ["--root", str(root), *args], clock=clock, transport=httpx2.MockTransport(server)
            )
            == code
        ), capsys.readouterr().err
        return capsys.readouterr().out

    cli.main(["init", str(root)])
    (root / ".miyagi" / "settings.toml").write_text(
        '[generate]\nkind = "openai-compatible"\nmodel = "local"\n'
        'base_url = "http://127.0.0.1:8080/v1"\n'
    )
    notes = tmp_path / "notes.md"
    notes.write_text("Counters are closures.")

    miyagi("generate", "--from", str(notes), "--into", "python/counter", "--language", "python")
    assert "All katas are valid" in miyagi("check")
    assert "Nothing to practise now" in miyagi("next")
    assert miyagi("verify", "python/counter") == "step 1 count: pass\nstep 2 reset: pass\n"
    miyagi("accept", "python/counter")
    assert "python/counter: never practised" in miyagi("next")
    assert "# count" in miyagi("start", "python/counter")
    assert (root / "work" / "python" / "counter" / "counter.txt").read_text() == "todo\n"
