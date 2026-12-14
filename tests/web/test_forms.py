"""Forms to create, move and delete katas, manage steps and correct the log."""

from collections.abc import Callable
from pathlib import Path

from starlette.testclient import TestClient

from miyagi.instance import Instance
from miyagi.services import Ctx, log

MakeKata = Callable[..., Path]


def _steps(instance: Instance, address: str) -> list[str]:
    return sorted(p.name for p in (instance.katas_dir / address / "steps").iterdir())


def test_create_a_kata(client: TestClient, instance: Instance) -> None:
    """The new-kata form writes the kata and shows it."""
    response = client.post(
        "/new",
        data={
            "kata": "python/fizzbuzz",
            "title": "Fizz Buzz",
            "description": "Classic",
            "language": "python",
            "test_command": "pytest",
        },
    )

    assert response.status_code == 200
    assert "Fizz Buzz" in response.text
    assert (instance.katas_dir / "python/fizzbuzz/kata.toml").is_file()
    refused = client.post("/new", data={"kata": "python/Bad Name"})
    assert refused.status_code == 400
    assert "kebab-case" in refused.text


def test_manage_steps(client: TestClient, instance: Instance, make_kata: MakeKata) -> None:
    """Add, move and remove steps."""
    make_kata("python/a", kata_id="k1")

    client.post("/kata/python/a/steps/add", data={"slug": "evaluate"})
    client.post("/kata/python/a/steps/add", data={"slug": "parse", "at": "1"})
    client.post("/kata/python/a/steps/mv", data={"from": "3", "to": "1"})
    client.post("/kata/python/a/steps/rm", data={"position": "2"})

    assert _steps(instance, "python/a") == ["01-evaluate", "02-start"]
    bad = client.post("/kata/python/a/steps/mv", data={"from": "x", "to": "1"})
    assert bad.status_code == 400


def test_move_and_delete_a_kata(
    client: TestClient, instance: Instance, make_kata: MakeKata
) -> None:
    """Move needs a target; delete needs the confirmation box."""
    make_kata("python/a", kata_id="k1")

    moved = client.post("/kata/python/a/mv", data={"target": "rust/a"})
    unconfirmed = client.post("/kata/rust/a/rm", data={})
    deleted = client.post("/kata/rust/a/rm", data={"confirm": "yes"})

    assert moved.status_code == 200
    assert unconfirmed.status_code == 400
    assert deleted.status_code == 200
    assert not (instance.katas_dir / "rust/a").exists()


def test_log_forms(client: TestClient, make_kata: MakeKata, ctx: Ctx) -> None:
    """Add, correct and delete log entries."""
    make_kata("python/a", kata_id="k1")

    client.post(
        "/log/add",
        data={"kata": "python/a", "outcome": "hard", "duration": "25m", "at": "", "note": "late"},
    )
    client.post(
        "/log/add",
        data={"kata": "python/a", "outcome": "easy", "duration": "5m", "at": "2026-11-30T08:00"},
    )
    [newest, oldest] = log.history(ctx)
    assert newest.steps[0].note == "late"
    assert oldest.finished_at.day == 30

    client.post(
        "/log/edit", data={"id": str(newest.id), "outcome": "easy", "duration": "", "note": "fixed"}
    )
    assert log.history(ctx)[0].outcome == "easy"
    assert log.history(ctx)[0].steps[0].note == "fixed"
    client.post("/log/edit", data={"id": str(newest.id), "outcome": "", "duration": "10m"})
    assert log.history(ctx)[0].duration_s == 600

    assert client.post("/log/rm", data={"run": str(newest.id)}).status_code == 400
    client.post("/log/rm", data={"run": str(newest.id), "confirm": "yes"})
    assert len(log.history(ctx)) == 1
    assert (
        client.post(
            "/log/add", data={"kata": "python/a", "outcome": "easy", "duration": ""}
        ).status_code
        == 400
    )
