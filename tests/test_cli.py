"""The command line: parse, call a service, print."""

import io
import json
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx2
import pytest

from miyagi import cli
from miyagi.clock import FixedClock
from miyagi.instance import Instance

MakeKata = Callable[..., Path]
SCRIPT = Path(sys.executable).parent / "miyagi"


@dataclass
class Result:
    code: int
    out: str
    err: str


@pytest.fixture
def run(
    instance: Instance, clock: FixedClock, capsys: pytest.CaptureFixture[str]
) -> Callable[..., Result]:
    """Run `miyagi --root <instance> ...` in this process."""

    def _run(*args: str, transport: httpx2.BaseTransport | None = None) -> Result:
        code = cli.main(["--root", str(instance.root), *args], clock=clock, transport=transport)
        captured = capsys.readouterr()
        return Result(code, captured.out, captured.err)

    return _run


Run = Callable[..., Result]


def test_help_through_the_console_script() -> None:
    """`miyagi --help` exits 0."""
    done = subprocess.run([SCRIPT, "--help"], capture_output=True, text=True, check=False)

    assert done.returncode == 0
    assert "miyagi" in done.stdout


def test_no_command_prints_help(run: Run) -> None:
    """A bare `miyagi` shows usage."""
    assert run().code == 2


def test_init(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Init makes an instance in the given folder, once."""
    assert cli.main(["init", str(tmp_path / "k")]) == 0
    assert (tmp_path / "k/.miyagi/miyagi.db").is_file()
    assert cli.main(["init", str(tmp_path / "k")]) == 1
    assert "already" in capsys.readouterr().err


def test_init_here(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Init with no folder uses the current one."""
    monkeypatch.chdir(tmp_path)

    assert cli.main(["init"]) == 0
    assert (tmp_path / "katas").is_dir()


def test_no_instance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Outside an instance, commands fail and suggest init."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("MIYAGI_ROOT", raising=False)

    assert cli.main(["list"]) == 1
    assert "miyagi init" in capsys.readouterr().err


def test_instance_from_the_environment(
    instance: Instance,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """`MIYAGI_ROOT` names the instance."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MIYAGI_ROOT", str(instance.root))

    assert cli.main(["list"]) == 0


def test_catalogue_commands(run: Run, instance: Instance) -> None:
    """New, step, list, show, check, mv and rm."""
    created = run(
        "new",
        "python/fizzbuzz",
        "--title",
        "Fizz Buzz",
        "--language",
        "python",
        "--test-command",
        "pytest",
        "--description",
        "Classic warm-up",
    )
    assert created.code == 0
    assert "python/fizzbuzz" in created.out
    assert run("new", "python/Fizz Buzz").code == 1
    assert run("step", "add", "python/fizzbuzz", "evaluate").code == 0
    assert run("step", "add", "python/fizzbuzz", "parse", "--at", "1").code == 0
    assert run("step", "mv", "python/fizzbuzz", "3", "2").code == 0
    assert run("step", "rm", "python/fizzbuzz", "1").code == 0
    steps = sorted(p.name for p in (instance.katas_dir / "python/fizzbuzz/steps").iterdir())
    assert steps == ["01-evaluate", "02-start"]

    listed = run("list")
    assert "python" in listed.out
    assert "fizzbuzz" in listed.out
    assert "Fizz Buzz" in listed.out
    assert "2 steps" in listed.out
    assert "never practised" in listed.out
    assert (
        run("list", "rust").out.strip() == "No katas yet: `miyagi new <skillset>/<kata>` makes one."
    )

    shown = run("show", "python/fizzbuzz")
    assert "Classic warm-up" in shown.out
    assert "pytest" in shown.out
    assert shown.out.index("1. evaluate") < shown.out.index("2. start")
    assert "due now" in shown.out

    assert run("check").code == 0
    assert run("mv", "python/fizzbuzz", "rust/fizzbuzz").code == 0
    assert run("rm", "rust/fizzbuzz", "--yes").code == 0
    assert "fizzbuzz" not in run("list").out


def test_rm_asks_first(run: Run, make_kata: MakeKata, monkeypatch: pytest.MonkeyPatch) -> None:
    """Rm deletes only on yes."""
    make_kata("python/a", kata_id="k1")
    monkeypatch.setattr("builtins.input", lambda _: "n")
    assert "Nothing deleted" in run("rm", "python/a").out
    assert "python/a" in run("list").out or "a " in run("list").out

    monkeypatch.setattr("builtins.input", lambda _: "y")
    assert run("rm", "python/a").code == 0
    assert "No katas" in run("list").out


def test_rm_with_no_terminal_declines(
    run: Run, make_kata: MakeKata, monkeypatch: pytest.MonkeyPatch
) -> None:
    """No answer means no."""

    def eof(_: str) -> str:
        raise EOFError

    make_kata("python/a", kata_id="k1")
    monkeypatch.setattr("builtins.input", eof)

    assert "Nothing deleted" in run("rm", "python/a").out


def test_check_reports_problems(run: Run, make_kata: MakeKata, instance: Instance) -> None:
    """Check names the folder at fault and exits non-zero; others warn and go on."""
    make_kata("python/a", kata_id="k1", steps=("01-x", "02-evaluate"))
    (instance.katas_dir / "python/a/steps/02-evaluate/PROMPT.md").unlink()

    checked = run("check")
    listed = run("list")

    assert checked.code == 1
    assert "katas/python/a/steps/02-evaluate: no PROMPT.md" in checked.out
    assert listed.code == 0
    assert "skipping" in listed.err


def test_session_commands(run: Run, make_kata: MakeKata, clock: FixedClock) -> None:
    """Start, pause, resume, park, status, reveal, done and abandon."""
    path = make_kata("python/fizzbuzz", kata_id="k1", steps=("01-parse", "02-evaluate"))
    (path / "steps/01-parse/.reference").mkdir()
    (path / "steps/01-parse/.reference/answer.py").write_text("print(42)")

    started = run("start", "python/fizzbuzz", "--timebox", "25m")
    assert started.code == 0
    assert "python/fizzbuzz step 1/2" in started.out
    assert "# 01-parse" in started.out
    assert "work/python/fizzbuzz" in started.out
    clock.advance(minutes=30)
    status = run("status")
    assert "running" in status.out
    assert "30m" in status.out
    assert "overrun by 5m" in status.out
    assert "paused" in run("pause").out
    assert run("pause").code == 1
    assert "running" in run("resume").out
    assert "print(42)" in run("reveal").out
    assert run("done", "meh").code == 1
    assert "easy, normal, hard, wrong" in run("done", "meh").err
    assert "step 2/2 next" in run("done", "hard", "--note", "tricky").out
    run("start", "python/fizzbuzz", "--timebox", "10m")
    clock.advance(minutes=4)
    assert "6m left" in run("status").out
    assert "parked" in run("park").out
    assert "Parked: python/fizzbuzz step 2/2" in run("status").out
    assert "Abandoned" in run("abandon", "python/fizzbuzz").out
    run("start", "python/fizzbuzz")
    finished = run("done", "normal")
    assert "run complete: hard" in finished.out
    assert "No attempt is active or parked." in run("status").out
    run("start", "python/fizzbuzz")
    assert "Abandoned the run" in run("abandon", "--run").out
    assert run("abandon").code == 1


def test_attempt_survives_a_new_process(instance: Instance, make_kata: MakeKata) -> None:
    """An attempt started in one process is still running in the next."""
    make_kata("python/fizzbuzz", kata_id="k1")
    env = {k: v for k, v in os.environ.items() if k != "MIYAGI_ROOT"}

    def miyagi(*args: str) -> str:
        done = subprocess.run(
            [SCRIPT, "--root", str(instance.root), *args],
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        return done.stdout

    miyagi("start", "python/fizzbuzz")

    assert "Active: python/fizzbuzz step 1/1" in miyagi("status")


def test_log_commands(run: Run, make_kata: MakeKata, clock: FixedClock) -> None:
    """Log add, history, edit, rm and stats."""
    make_kata("python/fizzbuzz", kata_id="k1")
    make_kata("python/never", kata_id="k2")
    assert "Nothing logged yet." in run("log").out
    with pytest.raises(SystemExit):
        run("log", "add", "python/fizzbuzz", "easy")
    assert run("log", "add", "python/fizzbuzz", "easy", "--duration", "nope").code == 1
    added = run("log", "add", "python/fizzbuzz", "hard", "--duration", "25m", "--note", "no timer")
    assert added.code == 0
    run("log", "add", "python/fizzbuzz", "easy", "--duration", "5", "--at", "2026-11-30T09:00")

    history = run("log", "python/fizzbuzz")
    assert history.out.index("hard") < history.out.index("easy")
    assert "25m" in history.out
    assert "no timer" in history.out
    assert len(run("log", "--limit", "1").out.strip().splitlines()) == 2

    assert (
        run("log", "edit", "1", "--outcome", "normal", "--duration", "20m", "--note", "x").code == 0
    )
    assert "normal" in run("log", "python").out
    assert run("log", "edit", "1").code == 1

    stats = run("stats")
    assert "2 runs" in stats.out
    assert "Never practised: python/never" in stats.out

    assert run("log", "rm", "1", "--yes").code == 0
    assert run("log", "rm", "1", "--yes").code == 1


def test_log_shows_deleted_katas(run: Run, make_kata: MakeKata) -> None:
    """History of a deleted kata is marked."""
    make_kata("python/fizzbuzz", kata_id="k1")
    run("log", "add", "python/fizzbuzz", "easy", "--duration", "5m")
    run("rm", "python/fizzbuzz", "--yes")

    assert "python/fizzbuzz (deleted)" in run("log", "--all").out


def test_log_rm_asks_first(run: Run, make_kata: MakeKata, monkeypatch: pytest.MonkeyPatch) -> None:
    """Log rm deletes only on yes."""
    make_kata("python/fizzbuzz", kata_id="k1")
    run("log", "add", "python/fizzbuzz", "easy", "--duration", "5m")
    monkeypatch.setattr("builtins.input", lambda _: "")

    assert "Nothing deleted" in run("log", "rm", "1").out
    assert "easy" in run("log").out


def test_next(run: Run, make_kata: MakeKata, clock: FixedClock) -> None:
    """Next lists what to do, or says when the next kata is due."""
    make_kata("python/a", kata_id="k1", steps=("01-x", "02-y"))
    make_kata("rust/b", kata_id="k2")
    assert "never practised" in run("next").out
    run("start", "python/a")
    run("done", "easy")
    listed = run("next", "-n", "1")
    assert "python/a: step 2/2" in listed.out
    assert "rust/b" not in listed.out
    run("start", "python/a")
    run("done", "easy")
    run("log", "add", "rust/b", "normal", "--duration", "5m")

    nothing = run("next")

    assert "Nothing to practise" in nothing.out
    assert "rust/b is due on" in nothing.out
    clock.advance(days=1)
    assert "due since" in run("next", "rust").out


def test_show_with_history(run: Run, make_kata: MakeKata, clock: FixedClock) -> None:
    """Show includes the schedule and a run in progress."""
    make_kata("python/a", kata_id="k1", steps=("01-x", "02-y"))
    run("log", "add", "python/a", "easy", "--duration", "5m")
    run("start", "python/a")
    run("park")

    shown = run("show", "python/a")
    listed = run("list")

    assert "box 2" in shown.out
    assert "due on" in shown.out
    assert "in progress: step 1/2 (parked)" in shown.out
    assert "1 run" in listed.out


def test_local_time_in_history(run: Run, make_kata: MakeKata) -> None:
    """Times are shown in the machine's zone."""
    make_kata("python/a", kata_id="k1")
    at = datetime(2026, 12, 1, 17, 0, tzinfo=UTC)
    run("log", "add", "python/a", "easy", "--duration", "5m", "--at", at.isoformat())

    assert at.astimezone().strftime("%Y-%m-%d %H:%M") in run("log").out


LOCAL = "http://127.0.0.1:8080/v1"
GENERATE_SETTINGS = (
    f'[generate]\nkind = "openai-compatible"\nmodel = "local"\nbase_url = "{LOCAL}"\n'
)
KATA_ANSWER: dict[str, object] = {
    "title": "Closures",
    "description": "Practise closures.",
    "test_command": "sh test.sh",
    "steps": [
        {
            "slug": slug,
            "prompt": f"# {slug}\n",
            "files": [
                {"path": "test.sh", "role": "test", "contents": f"grep {word} counter.py\n"},
                {"path": "counter.py", "role": "reference", "contents": f"{word} = 1\n"},
            ],
        }
        for slug, word in (("counter", "count"), ("late-binding", "late"))
    ],
}


def completions(answer: dict[str, object], seen: list[str] | None = None) -> httpx2.MockTransport:
    """A local OpenAI-compatible server answering every request with `answer`."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        if seen is not None:
            seen.append(request.content.decode())
        content = json.dumps(answer)
        return httpx2.Response(200, json={"choices": [{"message": {"content": content}}]})

    return httpx2.MockTransport(handler)


@pytest.fixture
def configured(instance: Instance) -> Instance:
    """An instance whose `generate` job goes to a local server."""
    (instance.root / ".miyagi" / "settings.toml").write_text(GENERATE_SETTINGS)
    return instance


def test_generate_from_a_file_writes_a_draft(
    run: Run, configured: Instance, tmp_path: Path
) -> None:
    """Generate reads the file, asks the provider, and writes a draft it can verify."""
    notes = tmp_path / "notes.md"
    notes.write_text("Closures remember their scope.")
    seen: list[str] = []

    result = run(
        "generate",
        "--from",
        str(notes),
        "--into",
        "python/closures",
        "--language",
        "python",
        "--steps",
        "2",
        transport=completions(KATA_ANSWER, seen),
    )

    assert result.code == 0, result.err
    assert "Generated draft python/closures with 2 steps" in result.out
    assert "miyagi accept python/closures" in result.out
    assert "Closures remember their scope." in seen[0]
    assert (configured.katas_dir / "python" / "closures" / "kata.toml").is_file()
    assert run("check").code == 0


def test_generate_from_stdin(
    run: Run, configured: Instance, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`--from -` reads stdin."""
    monkeypatch.setattr("sys.stdin", io.StringIO("piped notes"))
    seen: list[str] = []

    result = run(
        "generate",
        "--from",
        "-",
        "--into",
        "python/closures",
        "--language",
        "python",
        transport=completions(KATA_ANSWER, seen),
    )

    assert result.code == 0, result.err
    assert "piped notes" in seen[0]


def test_generate_without_a_provider_shows_how_to_set_one(run: Run, tmp_path: Path) -> None:
    """No `generate` provider: say so, show how, exit non-zero."""
    result = run("generate", "--from", "-", "--into", "python/x", "--language", "python")

    assert result.code == 1
    assert "no provider is configured for `generate`" in result.err
    assert "[generate]" in result.err


def test_generate_refuses_an_unsupported_source(run: Run, configured: Instance) -> None:
    """A video URL is refused, listing the kinds; no request is made."""
    seen: list[str] = []

    result = run(
        "generate",
        "--from",
        "https://www.youtube.com/watch?v=x",
        "--into",
        "python/x",
        "--language",
        "python",
        transport=completions(KATA_ANSWER, seen),
    )

    assert result.code == 1
    assert "unsupported source" in result.err
    assert "text or Markdown file" in result.err
    assert seen == []


def test_generate_with_the_server_down_changes_nothing(
    run: Run, configured: Instance, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unreachable provider is one line and a non-zero exit."""
    monkeypatch.setattr("sys.stdin", io.StringIO("notes"))

    def down(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused")

    result = run(
        "generate",
        "--from",
        "-",
        "--into",
        "python/x",
        "--language",
        "python",
        transport=httpx2.MockTransport(down),
    )

    assert result.code == 1
    assert result.err.endswith(f"\nmiyagi: the provider at {LOCAL} is unreachable\n")
    assert not (configured.katas_dir / "python").exists()


def test_drafts_are_listed_apart_and_not_started(run: Run, make_kata: MakeKata) -> None:
    """List shows drafts apart; start refuses one; accept makes it practisable."""
    make_kata("python/plain", kata_id="k1")
    path = make_kata("python/closures", kata_id="k2")
    with (path / "kata.toml").open("a") as toml:
        toml.write("draft = true\n")

    listed = run("list").out
    started = run("start", "python/closures")

    assert listed.index("python/closures") > listed.index("drafts")
    assert "closures" not in listed[: listed.index("drafts")]
    assert "(draft)" in run("show", "python/closures").out
    assert started.code == 1
    assert "miyagi accept python/closures" in started.err
    assert "python/closures" not in run("next").out
    assert run("accept", "python/closures").out == "python/closures is now an ordinary kata\n"
    assert "python/closures: never practised" in run("next").out


def test_example_add_and_rm(run: Run, make_kata: MakeKata) -> None:
    """Example marks and unmarks a kata."""
    make_kata("python/plain", kata_id="k1")

    assert "is an example" in run("example", "add", "python/plain").out
    assert "example: yes" in run("show", "python/plain").out
    assert "is no longer an example" in run("example", "rm", "python/plain").out


def test_translate(run: Run, configured: Instance, make_kata: MakeKata) -> None:
    """Translate writes a draft at the new address."""
    make_kata("python/two-sum", kata_id="k1", steps=("01-counter", "02-late-binding"))

    result = run(
        "translate",
        "python/two-sum",
        "--into",
        "go/two-sum",
        "--language",
        "go",
        transport=completions(KATA_ANSWER),
    )

    assert result.code == 0, result.err
    assert "Translated python/two-sum into draft go/two-sum" in result.out


def test_verify_reports_each_step(run: Run, configured: Instance, tmp_path: Path) -> None:
    """Verify prints pass or fail per step, with failing output, and exits non-zero on a fail."""
    notes = tmp_path / "notes.md"
    notes.write_text("x")
    run(
        "generate",
        "--from",
        str(notes),
        "--into",
        "python/closures",
        "--language",
        "python",
        transport=completions(KATA_ANSWER),
    )

    passing = run("verify", "python/closures")
    reference = configured.katas_dir / "python/closures/steps/02-late-binding/.reference"
    (reference / "counter.py").write_text("early = 1\n")
    failing = run("verify", "python/closures", "--timeout", "30")

    assert passing.code == 0
    assert passing.out == "step 1 counter: pass\nstep 2 late-binding: pass\n"
    assert failing.code == 1
    assert "step 2 late-binding: FAIL" in failing.out


def test_llm_check(run: Run, instance: Instance) -> None:
    """A working generate and an unreachable hint: shown as such, exit non-zero."""
    (instance.root / ".miyagi" / "settings.toml").write_text(
        GENERATE_SETTINGS
        + '[hint]\nkind = "openai-compatible"\nmodel = "small"\nbase_url = "http://127.0.0.1:9/v1"\n'
    )

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.port == 9:
            raise httpx2.ConnectError("refused")
        return httpx2.Response(200, json={"choices": [{"message": {"content": '{"ok": true}'}}]})

    result = run("llm", "check", transport=httpx2.MockTransport(handler))

    assert result.code == 1
    lines = result.out.splitlines()
    assert lines[0] == f"generate: openai-compatible local at {LOCAL}: working"
    assert lines[1].startswith("hint: openai-compatible small at http://127.0.0.1:9/v1: ")
    assert "unreachable" in lines[1]


def test_steps_made_of_prompts(
    run: Run, make_kata: MakeKata, make_prompts: Callable[..., list[Path]], clock: FixedClock
) -> None:
    """Show lists prompts; advance moves on; the log shows a step stopped early."""
    path = make_kata("python/concurrency", kata_id="k1", steps=("01-threads",))
    make_prompts(path / "steps/01-threads", "pool", "local", "workers")

    shown = run("show", "python/concurrency").out
    assert shown.index("1. pool") < shown.index("2. local") < shown.index("3. workers")
    assert "test_1.py" in shown
    assert "solution.py" not in shown

    assert run("advance").code == 1
    assert "prompt 1/3" in run("start", "python/concurrency").out
    clock.advance(minutes=5)
    advanced = run("advance")
    assert "python/concurrency step 1/1, prompt 2/3" in advanced.out
    assert "# local" in advanced.out
    assert "5m" in run("status").out
    run("done", "hard")
    assert "2/3 prompts" in run("log").out
