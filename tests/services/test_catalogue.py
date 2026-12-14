"""Creating, changing, listing and removing katas and their steps."""

from collections.abc import Callable
from pathlib import Path

import pytest

from miyagi import MiyagiError
from miyagi.clock import FixedClock
from miyagi.services import Ctx, catalogue, log, schedule, sessions

MakeKata = Callable[..., Path]


def _step_names(ctx: Ctx, address: str) -> list[str]:
    return sorted(p.name for p in (ctx.instance.katas_dir / address / "steps").iterdir())


def test_new_writes_the_kata(ctx: Ctx) -> None:
    """New writes the kata."""
    kata = catalogue.new_kata(
        ctx,
        "python/fizzbuzz",
        language="python",
        test_command="pytest",
        description="Classic warm-up",
    )

    assert (kata.title, kata.language, kata.test_command) == ("fizzbuzz", "python", "pytest")
    assert kata.description == "Classic warm-up"
    assert len(kata.id) == 36
    prompt = ctx.instance.katas_dir / "python/fizzbuzz/steps/01-start/PROMPT.md"
    assert "Classic warm-up" in prompt.read_text()


def test_new_with_a_title(ctx: Ctx) -> None:
    """New with a title."""
    assert catalogue.new_kata(ctx, "python/fizzbuzz", title="Fizz Buzz").title == "Fizz Buzz"


def test_new_refuses_a_taken_address(ctx: Ctx) -> None:
    """New refuses a taken address."""
    catalogue.new_kata(ctx, "python/fizzbuzz")
    toml = ctx.instance.katas_dir / "python/fizzbuzz/kata.toml"
    before = toml.read_text()

    with pytest.raises(MiyagiError, match="exists"):
        catalogue.new_kata(ctx, "python/fizzbuzz", title="Other")
    assert toml.read_text() == before


def test_new_refuses_an_invalid_name(ctx: Ctx) -> None:
    """New refuses an invalid name."""
    with pytest.raises(MiyagiError, match="kebab-case"):
        catalogue.new_kata(ctx, "python/Fizz Buzz")
    assert not (ctx.instance.katas_dir / "python").exists()


def test_add_a_step_at_the_end_or_a_position(ctx: Ctx) -> None:
    """Add a step at the end or a position."""
    catalogue.new_kata(ctx, "python/fizzbuzz")

    step = catalogue.add_step(ctx, "python/fizzbuzz", "evaluate")
    catalogue.add_step(ctx, "python/fizzbuzz", "parse", position=1)

    assert step.path.name == "02-evaluate"
    assert (ctx.instance.katas_dir / "python/fizzbuzz/steps/03-evaluate/PROMPT.md").is_file()
    assert _step_names(ctx, "python/fizzbuzz") == ["01-parse", "02-start", "03-evaluate"]


def test_add_a_step_refuses_a_bad_slug_or_position(ctx: Ctx) -> None:
    """Add a step refuses a bad slug or position."""
    catalogue.new_kata(ctx, "python/fizzbuzz")

    with pytest.raises(MiyagiError, match="kebab-case"):
        catalogue.add_step(ctx, "python/fizzbuzz", "Bad Slug")
    with pytest.raises(MiyagiError, match="position"):
        catalogue.add_step(ctx, "python/fizzbuzz", "late", position=3)


def test_move_a_step(ctx: Ctx, make_kata: MakeKata) -> None:
    """Move a step."""
    make_kata("python/calc", kata_id="k1", steps=("01-a", "02-b", "03-c"))

    catalogue.move_step(ctx, "python/calc", from_position=3, to_position=1)

    assert _step_names(ctx, "python/calc") == ["01-c", "02-a", "03-b"]
    with pytest.raises(MiyagiError, match="position"):
        catalogue.move_step(ctx, "python/calc", from_position=4, to_position=1)


def test_remove_a_step_but_never_the_last(ctx: Ctx, make_kata: MakeKata) -> None:
    """Remove a step but never the last."""
    make_kata("python/calc", kata_id="k1", steps=("01-a", "02-b"))

    catalogue.remove_step(ctx, "python/calc", 1)

    assert _step_names(ctx, "python/calc") == ["01-b"]
    with pytest.raises(MiyagiError, match="last step"):
        catalogue.remove_step(ctx, "python/calc", 1)


def test_unknown_kata(ctx: Ctx) -> None:
    """Unknown kata."""
    with pytest.raises(MiyagiError, match="no kata python/nope"):
        catalogue.add_step(ctx, "python/nope", "x")


def test_invalid_kata_is_skipped_with_a_warning(ctx: Ctx, make_kata: MakeKata) -> None:
    """Invalid kata is skipped with a warning."""
    make_kata("python/ok", kata_id="k1")
    make_kata("python/broken", kata_id="k2")
    (ctx.instance.katas_dir / "python/broken/steps/01-start/PROMPT.md").unlink()

    assert [v.kata.address for v in catalogue.overview(ctx)] == ["python/ok"]
    assert any("python/broken" in w for w in ctx.warnings)
    assert [p.path.name for p in catalogue.check(ctx)] == ["01-start"]


def test_move_keeps_history(ctx: Ctx, make_kata: MakeKata) -> None:
    """Move keeps history."""
    make_kata("python/fizzbuzz", kata_id="k1")
    log.add(ctx, "python/fizzbuzz", "easy", duration_s=600)
    (ctx.instance.work_dir / "python/fizzbuzz").mkdir(parents=True)

    catalogue.move_kata(ctx, "python/fizzbuzz", "rust/fizzbuzz")

    assert (ctx.instance.katas_dir / "rust/fizzbuzz/kata.toml").is_file()
    assert (ctx.instance.work_dir / "rust/fizzbuzz").is_dir()
    assert not (ctx.instance.katas_dir / "python/fizzbuzz").exists()
    assert catalogue.kata_view(ctx, "rust/fizzbuzz").summary.runs == 1


def test_move_by_hand_keeps_history(ctx: Ctx, make_kata: MakeKata) -> None:
    """Move by hand keeps history."""
    path = make_kata("python/fizzbuzz", kata_id="k1")
    log.add(ctx, "python/fizzbuzz", "easy", duration_s=600)
    (ctx.instance.katas_dir / "go").mkdir()
    path.rename(ctx.instance.katas_dir / "go/fizzbuzz")

    assert catalogue.kata_view(ctx, "go/fizzbuzz").summary.runs == 1


def test_move_refuses_a_taken_target(ctx: Ctx, make_kata: MakeKata) -> None:
    """Move refuses a taken target."""
    make_kata("python/a", kata_id="k1")
    make_kata("python/b", kata_id="k2")

    with pytest.raises(MiyagiError, match="exists"):
        catalogue.move_kata(ctx, "python/a", "python/b")
    assert (ctx.instance.katas_dir / "python/a").is_dir()


def test_remove_keeps_history(ctx: Ctx, make_kata: MakeKata) -> None:
    """Remove keeps history."""
    make_kata("python/fizzbuzz", kata_id="k1")
    log.add(ctx, "python/fizzbuzz", "easy", duration_s=600)
    sessions.start(ctx, "python/fizzbuzz")

    catalogue.remove_kata(ctx, "python/fizzbuzz")

    assert catalogue.overview(ctx) == []
    assert not (ctx.instance.work_dir / "python/fizzbuzz").exists()
    [run] = log.history(ctx)
    assert (run.address, run.deleted) == ("python/fizzbuzz", True)
    assert sessions.status(ctx).active is None


def test_overview_and_kata_view(ctx: Ctx, make_kata: MakeKata, clock: FixedClock) -> None:
    """Overview and kata view."""
    make_kata("python/b", kata_id="k1", steps=("01-a", "02-b"))
    make_kata("python/a", kata_id="k2")
    make_kata("rust/c", kata_id="k3")
    log.add(ctx, "python/b", "normal", duration_s=600)
    sessions.start(ctx, "python/b")
    sessions.done(ctx, "easy")

    views = catalogue.overview(ctx, skillset="python")
    view = catalogue.kata_view(ctx, "python/b")

    assert [v.kata.address for v in views] == ["python/a", "python/b"]
    assert view.summary.runs == 1
    assert view.schedule.box == 1
    assert view.progress is not None
    assert view.progress.next_step == 2
    assert views[0].schedule.box is None


def _draft(make_kata: MakeKata, address: str, kata_id: str) -> Path:
    path = make_kata(address, kata_id=kata_id)
    with (path / "kata.toml").open("a") as toml:
        toml.write("draft = true\n")
    return path


def test_accept_makes_a_draft_an_ordinary_kata(ctx: Ctx, make_kata: MakeKata) -> None:
    """Accept clears the mark: never practised, due now, offered by next."""
    _draft(make_kata, "python/closures", "k1")

    catalogue.accept(ctx, "python/closures")

    view = catalogue.kata_view(ctx, "python/closures")
    assert not view.kata.draft
    assert (view.schedule.box, view.summary.runs) == (None, 0)
    assert [i.kata.address for i in schedule.what_next(ctx).items] == ["python/closures"]


def test_accept_refuses_a_kata_that_is_not_a_draft(ctx: Ctx, make_kata: MakeKata) -> None:
    """Only a draft can be accepted."""
    make_kata("python/closures", kata_id="k1")

    with pytest.raises(MiyagiError, match="not a draft"):
        catalogue.accept(ctx, "python/closures")


def test_example_add_and_rm(ctx: Ctx, make_kata: MakeKata) -> None:
    """A kata is marked and unmarked as an example."""
    make_kata("python/closures", kata_id="k1")

    catalogue.set_example(ctx, "python/closures", example=True)
    assert ctx.kata("python/closures").example
    catalogue.set_example(ctx, "python/closures", example=False)
    assert not ctx.kata("python/closures").example


def test_drafts_stay_out_of_practice(ctx: Ctx, make_kata: MakeKata) -> None:
    """A draft is not offered by next, cannot be started, and is not 'never practised'."""
    _draft(make_kata, "python/closures", "k1")

    assert schedule.what_next(ctx).items == []
    with pytest.raises(MiyagiError, match=r"python/closures is a draft.*miyagi accept"):
        sessions.start(ctx, "python/closures")
    assert log.stats(ctx).never == []
