"""Running each step's tests against its reference, in a scratch folder."""

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from miyagi import MiyagiError
from miyagi.services import Ctx
from miyagi.services.verify import verify

MakeKata = Callable[..., Path]
# Passes when answer.txt says "ok"; shows what it found.
TEST = 'cat answer.txt; test "$(cat answer.txt)" = ok'


def tiny(make_kata: MakeKata, *, references: dict[str, str], test_command: str = TEST) -> Path:
    """A kata whose steps start with answer.txt = 'no' and whose references say `references`."""
    path = make_kata("sh/tiny", kata_id="k1", steps=("01-one", "02-two"))
    toml = path / "kata.toml"
    toml.write_text(toml.read_text().replace('"pytest"', json.dumps(test_command)))
    for step in ("01-one", "02-two"):
        (path / "steps" / step / "answer.txt").write_text("no")
        if step in references:
            (path / "steps" / step / ".reference").mkdir()
            (path / "steps" / step / ".reference" / "answer.txt").write_text(references[step])
    return path


def test_all_pass(ctx: Ctx, make_kata: MakeKata) -> None:
    """Every reference passes its step's tests."""
    tiny(make_kata, references={"01-one": "ok", "02-two": "ok"})

    results = verify(ctx, "sh/tiny")

    assert [(r.index, r.slug, r.passed) for r in results] == [(1, "one", True), (2, "two", True)]
    assert not (ctx.instance.work_dir / "sh").exists()


def test_a_failing_step_shows_its_output(ctx: Ctx, make_kata: MakeKata) -> None:
    """Step 2's reference fails: it is reported with the test output."""
    tiny(make_kata, references={"01-one": "ok", "02-two": "wrong"})

    results = verify(ctx, "sh/tiny")

    assert [r.passed for r in results] == [True, False]
    assert "wrong" in results[1].output


def test_earlier_references_are_in_place(ctx: Ctx, make_kata: MakeKata) -> None:
    """A later step builds on earlier references, the way a workspace builds on earlier work."""
    path = tiny(make_kata, references={"01-one": "ok", "02-two": "ok"})
    step = path / "steps" / "02-two"
    (step / "answer.txt").unlink()
    (step / ".reference" / "answer.txt").rename(step / ".reference" / "other.txt")

    assert [r.passed for r in verify(ctx, "sh/tiny")] == [True, True]


def test_a_step_without_a_reference_fails(ctx: Ctx, make_kata: MakeKata) -> None:
    """There is nothing to verify, which is a failure."""
    tiny(make_kata, references={"01-one": "ok"})

    results = verify(ctx, "sh/tiny")

    assert [r.passed for r in results] == [True, False]
    assert results[1].output == "no reference implementation"


def test_a_slow_test_times_out(ctx: Ctx, make_kata: MakeKata) -> None:
    """A test command that runs too long fails its step."""
    tiny(make_kata, references={"01-one": "ok", "02-two": "ok"}, test_command="sleep 5")

    results = verify(ctx, "sh/tiny", timeout_s=0.1)

    assert results[0].output == "timed out after 0.1 s"


def test_no_test_command_is_refused(ctx: Ctx, make_kata: MakeKata) -> None:
    """A kata without a test command cannot be verified."""
    tiny(make_kata, references={}, test_command="")

    with pytest.raises(MiyagiError, match="no test command"):
        verify(ctx, "sh/tiny")
