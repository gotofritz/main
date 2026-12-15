"""Generating and translating draft katas with the fake provider."""

import json
import tomllib
from collections.abc import Callable
from pathlib import Path

import pytest

from miyagi import MiyagiError
from miyagi.instance import Instance, set_flag
from miyagi.llm.fake import FakeProvider
from miyagi.llm.provider import ProviderError, UnusableAnswerError
from miyagi.services import Ctx, catalogue
from miyagi.services.generate import (
    ANSWER_SCHEMA,
    PROMPT_VERSIONS,
    choose_examples,
    generate,
    translate,
    validate,
)
from miyagi.sources.text import SourceText

MakeKata = Callable[..., Path]
SOURCE = SourceText(title="Closures", text="A closure remembers its scope.", origin="notes.md")


def step(slug: str) -> dict[str, object]:
    """A valid step."""
    return {
        "slug": slug,
        "prompt": f"# {slug}\n\nDo it.\n",
        "files": [
            {"path": "counter.py", "role": "starter", "contents": "def make(): ...\n"},
            {"path": f"test_{slug.replace('-', '_')}.py", "role": "test", "contents": "x = 1\n"},
            {"path": "counter.py", "role": "reference", "contents": "def make(): return 1\n"},
        ],
    }


def answer(*slugs: str) -> dict[str, object]:
    """A valid answer with these steps."""
    return {
        "title": "Closures",
        "description": "Practise closures.",
        "test_command": "pytest -q",
        "steps": [step(s) for s in slugs or ("counter", "late-binding")],
    }


def test_generated_kata_is_a_valid_draft(ctx: Ctx) -> None:
    """The answer becomes a draft kata: prompts, starters, tests and references."""
    fake = FakeProvider([answer()])

    kata = generate(ctx, provider=fake, source=SOURCE, address="python/closures", language="python")

    assert kata.address == "python/closures"
    assert kata.draft
    assert kata.language == "python"
    assert [s.slug for s in kata.steps] == ["counter", "late-binding"]
    first = kata.steps[0]
    assert first.prompts[0].text == "# counter\n\nDo it.\n"
    assert first.prompts[0].files() == ["PROMPT.md", "counter.py", "test_counter.py"]
    assert first.prompts[0].reference_files() == [("counter.py", "def make(): return 1\n")]
    assert (first.path / "counter.py").read_text() == "def make(): ...\n"
    toml = tomllib.loads((kata.path / "kata.toml").read_text())
    assert toml["generated_by"] == {
        "model": "fake-model",
        "prompt_version": PROMPT_VERSIONS["generate"],
        "source": "notes.md",
    }
    assert catalogue.check(ctx) == []
    assert not (ctx.instance.root / ".miyagi" / "generating").exists()


def test_the_provider_gets_source_target_and_schema(ctx: Ctx) -> None:
    """The request carries the source, the address, the language and the step count."""
    fake = FakeProvider([answer("a", "b", "c")])

    generate(
        ctx, provider=fake, source=SOURCE, address="python/closures", language="python", steps=3
    )

    call = fake.calls[0]
    request = call.messages[0]["content"]
    assert "A closure remembers its scope." in request
    assert "python/closures" in request
    assert "language: python" in request
    assert "exactly 3 steps" in request
    assert '"FizzBuzz"' in request  # the built-in example, with no examples in the instance
    assert call.schema == ANSWER_SCHEMA
    assert "katas" in call.system


def test_address_taken_is_refused_before_calling(ctx: Ctx, make_kata: MakeKata) -> None:
    """An existing kata is never overwritten, and the provider is not called."""
    make_kata("python/closures", kata_id="k1")
    fake = FakeProvider([])

    with pytest.raises(MiyagiError, match="python/closures exists"):
        generate(ctx, provider=fake, source=SOURCE, address="python/closures", language="python")
    assert fake.calls == []


def test_one_retry_with_the_problems(ctx: Ctx) -> None:
    """An invalid answer is sent back with its problems; a valid second answer is used."""
    bad = answer("Bad Slug")
    fake = FakeProvider([bad, answer()])

    kata = generate(ctx, provider=fake, source=SOURCE, address="python/closures", language="python")

    assert len(kata.steps) == 2
    retry = fake.calls[1].messages
    assert [m["role"] for m in retry] == ["user", "assistant", "user"]
    assert json.loads(retry[1]["content"]) == bad
    assert "kebab-case" in retry[2]["content"]


def test_unusable_answer_writes_nothing_and_keeps_it(ctx: Ctx, instance: Instance) -> None:
    """After two bad answers nothing is written; both are kept in `.miyagi/failed/`."""
    fake = FakeProvider([UnusableAnswerError("not JSON", raw="oops"), {"title": "half"}])

    with pytest.raises(MiyagiError, match=r"could not be turned into a kata.*\.miyagi/failed/"):
        generate(ctx, provider=fake, source=SOURCE, address="python/closures", language="python")

    assert not (instance.katas_dir / "python").exists()
    [failed] = (instance.root / ".miyagi" / "failed").iterdir()
    assert failed.name == "20261201T120000Z-python-closures.json"
    kept = json.loads(failed.read_text())
    assert kept["provider"] == "fake fake-model"
    assert [a["answer"] for a in kept["attempts"]] == ["oops", {"title": "half"}]
    assert kept["attempts"][0]["problems"] == ["not JSON"]


def test_provider_failure_changes_nothing(ctx: Ctx, instance: Instance) -> None:
    """An unreachable provider is reported as is; nothing is written or kept."""
    fake = FakeProvider([ProviderError("the provider at http://x is unreachable")])

    with pytest.raises(ProviderError, match="unreachable"):
        generate(ctx, provider=fake, source=SOURCE, address="python/closures", language="python")

    assert not (instance.root / ".miyagi" / "failed").exists()
    assert list(instance.katas_dir.iterdir()) == []


def bad_files(*files: dict[str, str]) -> dict[str, object]:
    """An answer whose one step has these files."""
    return {**answer(), "steps": [{"slug": "a", "prompt": "p", "files": list(files)}]}


@pytest.mark.parametrize(
    ("bad", "problem"),
    [
        ("nonsense", "not a JSON object"),
        ({**answer(), "title": ""}, "title must be"),
        ({**answer(), "test_command": 3}, "test_command must be"),
        ({**answer(), "steps": []}, "at least one step"),
        ({**answer(), "steps": ["x"]}, "step 1 must be an object"),
        ({**answer(), "steps": [{"slug": 1, "prompt": "p", "files": []}]}, "step 1: slug must be"),
        ({**answer(), "steps": [{"slug": "a", "prompt": "", "files": []}]}, "step 1: prompt must"),
        (
            {**answer(), "steps": [{"slug": "a", "prompt": "p", "files": "x"}]},
            "files must be a list",
        ),
        ({**answer(), "steps": [step("a"), step("a")]}, "step 2: slug a is used twice"),
        (bad_files({"path": "a.py", "role": "x", "contents": ""}), "role must be one of"),
        (bad_files({"path": "a.py", "role": "test"}), "contents must be"),
        (bad_files({"path": "../a.py", "role": "test", "contents": ""}), "relative path"),
        (bad_files({"path": "/a.py", "role": "test", "contents": ""}), "relative path"),
        (bad_files({"path": ".reference/a.py", "role": "test", "contents": ""}), "relative path"),
        (bad_files({"path": "PROMPT.md", "role": "starter", "contents": ""}), "PROMPT.md"),
        (
            bad_files(
                {"path": "a.py", "role": "test", "contents": ""},
                {"path": "a.py", "role": "starter", "contents": ""},
            ),
            "a.py twice",
        ),
        (bad_files({"path": "a.py", "role": "reference", "contents": ""}), "no test file"),
        (bad_files({"path": "t.py", "role": "test", "contents": ""}), "no reference file"),
    ],
)
def test_validate_names_each_problem(bad: object, problem: str) -> None:
    """Each kind of invalid answer is explained."""
    assert any(problem in p for p in validate(bad, steps=None)), validate(bad, steps=None)


def test_validate_checks_the_step_count() -> None:
    """With a step count asked for, another count is a problem."""
    assert validate(answer("a", "b"), steps=2) == []
    assert validate(answer("a", "b"), steps=3) == ["asked for 3 steps, got 2"]


def test_examples_prefer_the_skillset_then_the_language(ctx: Ctx, make_kata: MakeKata) -> None:
    """Up to three examples: the target skillset first, then the language; no drafts."""
    for address, kata_id in [
        ("go/a", "g1"),
        ("python/b", "p1"),
        ("python/c", "p2"),
        ("python/d", "p3"),
        ("snippets/e", "s1"),
        ("python/not-example", "p4"),
    ]:
        path = make_kata(address, kata_id=kata_id)
        if address != "python/not-example":
            set_flag(path, "example", value=True)
        if address == "go/a":
            toml = path / "kata.toml"
            toml.write_text(toml.read_text().replace('"python"', '"go"'))
    set_flag(ctx.instance.katas_dir / "python" / "d", "draft", value=True)

    chosen = choose_examples(ctx, skillset="python", language="python")

    assert [k.address for k in chosen] == ["python/b", "python/c", "snippets/e"]


def test_examples_are_sent_without_references(ctx: Ctx, make_kata: MakeKata) -> None:
    """An example's prompts and files are sent; its reference stays home."""
    path = make_kata("python/b", kata_id="p1")
    set_flag(path, "example", value=True)
    (path / "steps" / "01-start" / "test_x.py").write_text("def test_x(): pass\n")
    (path / "steps" / "01-start" / ".reference").mkdir()
    (path / "steps" / "01-start" / ".reference" / "x.py").write_text("SECRET = 1\n")
    fake = FakeProvider([answer()])

    generate(ctx, provider=fake, source=SOURCE, address="python/closures", language="python")

    request = fake.calls[0].messages[0]["content"]
    assert "def test_x(): pass" in request
    assert "SECRET" not in request
    assert "FizzBuzz" not in request


def test_examples_with_prompts_are_sent_without_references(
    ctx: Ctx, make_kata: MakeKata, make_prompts: Callable[..., list[Path]]
) -> None:
    """A step made of prompts is sent prompt by prompt; its references stay home."""
    path = make_kata("python/b", kata_id="p1")
    set_flag(path, "example", value=True)
    make_prompts(path / "steps" / "01-start", "pool", "local")
    fake = FakeProvider([answer()])

    generate(ctx, provider=fake, source=SOURCE, address="python/closures", language="python")

    request = fake.calls[0].messages[0]["content"]
    assert request.index("# pool") < request.index("# local")
    assert "test_2.py" in request
    assert "after pool" not in request


def test_translate_keeps_the_steps_and_names_the_original(ctx: Ctx, make_kata: MakeKata) -> None:
    """The translation is a draft with as many steps, its source the original kata."""
    path = make_kata("python/two-sum", kata_id="k1", steps=("01-pairs", "02-fast"))
    (path / "steps" / "01-pairs" / ".reference").mkdir()
    (path / "steps" / "01-pairs" / ".reference" / "x.py").write_text("SECRET = 1\n")
    fake = FakeProvider([answer("pairs"), answer("pairs", "fast")])

    kata = translate(
        ctx, provider=fake, original="python/two-sum", address="go/two-sum", language="go"
    )

    assert kata.draft
    assert (kata.language, len(kata.steps)) == ("go", 2)
    toml = tomllib.loads((kata.path / "kata.toml").read_text())
    assert toml["generated_by"]["source"] == "python/two-sum"
    assert toml["generated_by"]["prompt_version"] == PROMPT_VERSIONS["translate"]
    request = fake.calls[0].messages[0]["content"]
    assert "language: go" in request
    assert "SECRET" not in request
    assert "asked for 2 steps, got 1" in fake.calls[1].messages[2]["content"]
