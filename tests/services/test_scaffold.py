"""Prompt scaffolding: adding placeholder prompts and completing them."""

from collections.abc import Callable
from pathlib import Path

import pytest

from miyagi import MiyagiError
from miyagi.llm.fake import FakeProvider
from miyagi.llm.provider import UnusableAnswerError
from miyagi.services import Ctx, catalogue
from miyagi.services.scaffold import (
    add_prompt,
    complete_prompt,
    find_step,
    placeholder_code,
    placeholder_prompt,
    placeholder_reference,
)

MakeKata = Callable[..., Path]
MakePrompts = Callable[..., list[Path]]


@pytest.fixture
def concurrency(make_kata: MakeKata, make_prompts: MakePrompts) -> Path:
    """A Python kata whose one step has one prompt, `pool`."""
    path = make_kata("python/concurrency", kata_id="k1", steps=("01-threads",))
    make_prompts(path / "steps/01-threads", "pool")
    return path


def _names(folder: Path) -> list[str]:
    return sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file())


def test_add_a_prompt_with_its_own_placeholders(ctx: Ctx, concurrency: Path) -> None:
    """Python: PROMPT.md, thread_local.py and .reference/thread_local.py, nothing carried over."""
    prompt = add_prompt(ctx, "python/concurrency", 1, "thread-local")

    folder = concurrency / "steps/01-threads/prompts/02-thread-local"
    assert prompt.path == folder
    assert _names(folder) == [".reference/thread_local.py", "PROMPT.md", "thread_local.py"]
    assert (folder / "PROMPT.md").read_text() == placeholder_prompt("thread-local")
    assert (folder / "thread_local.py").read_text() == placeholder_code("python")
    assert (folder / ".reference/thread_local.py").read_text() == placeholder_reference("python")
    assert placeholder_prompt("thread-local").startswith("# Thread local\n")
    assert placeholder_code("python") == "# write your solution here\n"


def test_a_python_reference_runs_with_uv() -> None:
    """A Python reference starts with inline script metadata, for `uv run`."""
    assert placeholder_reference("python") == (
        "# /// script\n# dependencies = []\n# ///\n\n# write your solution here\n"
    )
    assert placeholder_reference("rust") == placeholder_code("rust")


def test_add_to_a_step_without_prompts(ctx: Ctx) -> None:
    """The first prompt of a new kata's empty step goes straight into prompts/."""
    catalogue.new_kata(ctx, "python/calc", language="python")

    prompt = add_prompt(ctx, "python/calc", 1, "parse")

    step = ctx.instance.katas_dir / "python/calc/steps/01-start"
    assert prompt.path == step / "prompts/01-parse"
    assert sorted(p.name for p in step.iterdir()) == ["prompts"]  # .gitkeep is gone
    assert [p.slug for p in ctx.kata("python/calc").steps[0].prompts] == ["parse"]


def test_add_slugifies_the_name(ctx: Ctx, concurrency: Path) -> None:
    """A loose name becomes a kebab-case slug."""
    prompt = add_prompt(ctx, "python/concurrency", 1, "Non-concurrent")

    assert prompt.path.name == "02-non-concurrent"
    assert (prompt.path / "non_concurrent.py").is_file()


def test_add_at_a_position_renumbers_the_others(ctx: Ctx, concurrency: Path) -> None:
    """--at 1 puts it first."""
    add_prompt(ctx, "python/concurrency", 1, "setup", position=1)

    step = ctx.kata("python/concurrency").steps[0]
    assert [p.slug for p in step.prompts] == ["setup", "pool"]


def test_a_language_miyagi_does_not_know(ctx: Ctx, make_kata: MakeKata) -> None:
    """COBOL gets .txt placeholders."""
    path = make_kata("cobol/ledger", kata_id="k1")
    toml = path / "kata.toml"
    toml.write_text(toml.read_text().replace('"python"', '"cobol"'))

    prompt = add_prompt(ctx, "cobol/ledger", 1, "pool")

    assert "pool.txt" in _names(prompt.path)
    assert ".reference/pool.txt" in _names(prompt.path)


def test_a_step_with_a_single_prompt_md_becomes_a_step_of_prompts(
    ctx: Ctx, make_kata: MakeKata
) -> None:
    """Its files, .reference/ included, move to prompts/01-<step slug>/."""
    path = make_kata("python/fizzbuzz", kata_id="k1", steps=("01-parse", "02-evaluate"))
    step = path / "steps/02-evaluate"
    (step / "test_evaluate.py").write_text("")
    (step / ".reference").mkdir()
    (step / ".reference/evaluate.py").write_text("x = 1\n")

    add_prompt(ctx, "python/fizzbuzz", 2, "mod")

    assert _names(step) == [
        "prompts/01-evaluate/.reference/evaluate.py",
        "prompts/01-evaluate/PROMPT.md",
        "prompts/01-evaluate/test_evaluate.py",
        "prompts/02-mod/.reference/mod.py",
        "prompts/02-mod/PROMPT.md",
        "prompts/02-mod/mod.py",
    ]
    assert [p.slug for p in ctx.kata("python/fizzbuzz").steps[1].prompts] == ["evaluate", "mod"]


def test_add_refuses_a_bad_slug_step_or_position(ctx: Ctx, concurrency: Path) -> None:
    """Names follow the catalogue's rules; steps and positions must exist."""
    with pytest.raises(MiyagiError, match="kebab-case"):
        add_prompt(ctx, "python/concurrency", 1, "!!!")
    with pytest.raises(MiyagiError, match="no step 2"):
        add_prompt(ctx, "python/concurrency", 2, "x")
    with pytest.raises(MiyagiError, match="position"):
        add_prompt(ctx, "python/concurrency", 1, "x", position=5)
    with pytest.raises(MiyagiError, match="already has a prompt 'pool'"):
        add_prompt(ctx, "python/concurrency", 1, "pool")


def test_find_step_from_inside_a_step_folder(ctx: Ctx, concurrency: Path) -> None:
    """Inside a step folder, or a prompt folder in it, the kata and step come from the path."""
    step = concurrency / "steps/01-threads"

    assert find_step(ctx, step) == ("python/concurrency", 1)
    assert find_step(ctx, step / "prompts/01-pool/.reference") == ("python/concurrency", 1)
    with pytest.raises(MiyagiError, match="not inside a step"):
        find_step(ctx, concurrency)


NOTES = "- print done\n- one line, nothing else\n"
GOOD: dict[str, object] = {
    "prompt": "# Pool\n\nWrite `pool.sh`: it prints `done`.\n",
    "tests": [{"path": "test.sh", "contents": "sh pool.sh | grep -qx done\n"}],
    "implementation": [{"path": "pool.sh", "contents": "# print the word done\n"}],
}


@pytest.fixture
def shell(make_kata: MakeKata) -> Path:
    """A shell kata whose one prompt has a written reference and rough notes."""
    path = make_kata("sh/pool", kata_id="k1", steps=("01-pool",))
    toml = path / "kata.toml"
    toml.write_text(
        toml.read_text().replace('"python"', '"bash"').replace('"pytest"', '"sh test.sh"')
    )
    step = path / "steps/01-pool"
    (step / "PROMPT.md").write_text(NOTES)
    (step / ".reference").mkdir()
    (step / ".reference/pool.sh").write_text("echo done\n")
    return step


def test_complete_writes_tests_prompt_and_stub_and_keeps_the_notes(ctx: Ctx, shell: Path) -> None:
    """The answer is written, the notes are kept, and the tests need the solution."""
    fake = FakeProvider([GOOD])

    done = complete_prompt(ctx, "sh/pool", 1, 1, provider=fake, timeout_s=30)

    assert (shell / "PROMPT.md").read_text() == GOOD["prompt"]
    assert (shell / "test.sh").read_text() == "sh pool.sh | grep -qx done\n"
    assert (shell / "pool.sh").read_text() == "# print the word done\n"
    assert (shell / ".reference/NOTES.md").read_text() == NOTES
    assert (shell / ".reference/pool.sh").read_text() == "echo done\n"
    assert done.written == ["PROMPT.md", "test.sh", "pool.sh"]
    assert (done.passed, done.vacuous, done.retried) == (True, False, False)
    [call] = fake.calls
    request = call.messages[0]["content"]
    for part in (NOTES, "echo done", "sh test.sh", "bash", "pool.sh"):
        assert part in request
    assert "pool.sh" in call.system or "implementation" in call.system


def test_run_again_reads_the_kept_notes(ctx: Ctx, shell: Path) -> None:
    """A second run sends the notes, not its own finished PROMPT.md."""
    fake = FakeProvider([GOOD, GOOD])
    complete_prompt(ctx, "sh/pool", 1, 1, provider=fake, timeout_s=30)

    complete_prompt(ctx, "sh/pool", 1, 1, provider=fake, timeout_s=30)

    request = fake.calls[1].messages[0]["content"]
    assert NOTES in request
    assert "Write `pool.sh`" not in request
    assert (shell / ".reference/NOTES.md").read_text() == NOTES


def test_placeholders_left_call_no_provider(ctx: Ctx, concurrency: Path) -> None:
    """An untouched prompt or reference is refused before any request."""
    prompt = add_prompt(ctx, "python/concurrency", 1, "thread-local")
    fake = FakeProvider([])

    with pytest.raises(MiyagiError, match=r"PROMPT\.md is still the placeholder"):
        complete_prompt(ctx, "python/concurrency", 1, 2, provider=fake, timeout_s=30)
    (prompt.path / "PROMPT.md").write_text("- notes\n")
    with pytest.raises(MiyagiError, match="reference is still the placeholder"):
        complete_prompt(ctx, "python/concurrency", 1, 2, provider=fake, timeout_s=30)
    assert not (prompt.path / ".reference/NOTES.md").exists()


def test_tests_that_pass_without_the_solution_are_flagged(ctx: Ctx, shell: Path) -> None:
    """A stub that already does the work: the files stay, with a warning."""
    lazy = {**GOOD, "implementation": [{"path": "pool.sh", "contents": "echo done\n"}]}

    done = complete_prompt(ctx, "sh/pool", 1, 1, provider=FakeProvider([lazy]), timeout_s=30)

    assert (done.passed, done.vacuous) == (True, True)


def test_failing_tests_get_one_retry_with_the_output(ctx: Ctx, shell: Path) -> None:
    """Tests that fail with the reference are sent back once, with what the run printed."""
    broken = {**GOOD, "tests": [{"path": "test.sh", "contents": "echo boom; exit 1\n"}]}
    fake = FakeProvider([broken, GOOD])

    done = complete_prompt(ctx, "sh/pool", 1, 1, provider=fake, timeout_s=30)

    assert (done.passed, done.retried) == (True, True)
    assert "boom" in fake.calls[1].messages[-1]["content"]


def test_tests_that_fail_twice_are_kept_and_reported(ctx: Ctx, shell: Path) -> None:
    """After the retry, the last files stay and the output is reported."""
    broken = {**GOOD, "tests": [{"path": "test.sh", "contents": "echo boom; exit 1\n"}]}

    done = complete_prompt(
        ctx, "sh/pool", 1, 1, provider=FakeProvider([broken, broken]), timeout_s=30
    )

    assert not done.passed
    assert "boom" in done.output
    assert (shell / "test.sh").read_text() == "echo boom; exit 1\n"


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({"tests": [{"path": "../escape.sh", "contents": ""}]}, "inside the prompt folder"),
        ({"tests": [{"path": "/abs.sh", "contents": ""}]}, "inside the prompt folder"),
        ({"tests": [{"path": ".reference/x.sh", "contents": ""}]}, ".reference"),
        ({"tests": [{"path": "PROMPT.md", "contents": ""}]}, "PROMPT.md"),
        ({"implementation": [{"path": "other.sh", "contents": ""}]}, "no reference file"),
        ({"prompt": 3}, "prompt"),
    ],
)
def test_unusable_answers_change_nothing(
    ctx: Ctx, shell: Path, change: dict[str, object], problem: str
) -> None:
    """A bad path or shape gets one retry, then a one-line error, and nothing is written."""
    bad = {**GOOD, **change}
    fake = FakeProvider([bad, bad])

    with pytest.raises(MiyagiError, match=problem):
        complete_prompt(ctx, "sh/pool", 1, 1, provider=fake, timeout_s=30)

    assert len(fake.calls) == 2
    assert (shell / "PROMPT.md").read_text() == NOTES
    assert not (shell / ".reference/NOTES.md").exists()
    assert not (shell / "test.sh").exists()


def test_an_answer_that_is_not_json_is_retried(ctx: Ctx, shell: Path) -> None:
    """An unusable answer from the provider counts like a bad shape."""
    fake = FakeProvider([UnusableAnswerError("the answer is not JSON", raw="nope"), GOOD])

    done = complete_prompt(ctx, "sh/pool", 1, 1, provider=fake, timeout_s=30)

    assert done.passed
    assert fake.calls[1].messages[1] == {"role": "assistant", "content": "nope"}


def test_earlier_prompts_are_context(ctx: Ctx, concurrency: Path) -> None:
    """Prompt 2's request holds prompt 1's PROMPT.md, tests and reference."""
    prompt = add_prompt(ctx, "python/concurrency", 1, "thread-local")
    (prompt.path / "PROMPT.md").write_text("- notes for two\n")
    (prompt.path / ".reference/thread_local.py").write_text("LOCAL = 1\n")
    fake = FakeProvider([UnusableAnswerError("x", raw=""), UnusableAnswerError("x", raw="")])

    with pytest.raises(MiyagiError):
        complete_prompt(ctx, "python/concurrency", 1, 2, provider=fake, timeout_s=30)

    request = fake.calls[0].messages[0]["content"]
    for part in ("# pool", "test_1.py", "# after pool", "- notes for two", "LOCAL = 1"):
        assert part in request
