"""Every OpenSpec scenario has a test, and every test's scenario exists.

A test names the scenario it covers with
`@pytest.mark.scenario("<capability>", "<scenario name>")`; `make scenarios`
runs this file. Only `openspec/specs/` counts: a change's scenarios join it
when the change is archived.
"""

from pathlib import Path

from scenarios import Scenario, check, spec_scenarios, tagged_scenarios

ROOT = Path(__file__).parent.parent


def test_spec_scenarios_are_read_per_capability(tmp_path: Path) -> None:
    """Spec scenarios are read per capability."""
    spec = tmp_path / "practice-log/spec.md"
    spec.parent.mkdir()
    spec.write_text(
        "### Requirement: Log\n#### Scenario: Run logged\n- **WHEN** x\n#### Scenario: Empty \n"
    )

    assert spec_scenarios(tmp_path) == [
        Scenario("practice-log", "Run logged"),
        Scenario("practice-log", "Empty"),
    ]


def test_tags_are_read_from_the_tests(tmp_path: Path) -> None:
    """Tags are read from the tests without importing them, wherever they sit."""
    (tmp_path / "web").mkdir()
    (tmp_path / "web/test_pages.py").write_text(
        "import pytest\n\n"
        '@pytest.mark.scenario("web-ui", "Serve")\n'
        '@pytest.mark.scenario("web-ui", "Port taken")\n'
        "def test_serve() -> None: ...\n\n"
        "class TestX:\n"
        '    @pytest.mark.scenario("web-ui", "Serve")\n'
        "    def test_again(self) -> None: ...\n"
    )
    (tmp_path / "helpers.py").write_text('pytest.mark.scenario("not", "a test file")\n')

    assert tagged_scenarios(tmp_path) == [
        (Scenario("web-ui", "Serve"), "web/test_pages.py:3"),
        (Scenario("web-ui", "Port taken"), "web/test_pages.py:4"),
        (Scenario("web-ui", "Serve"), "web/test_pages.py:8"),
    ]


def test_check_names_untested_unknown_and_duplicate_scenarios() -> None:
    """The check names untested scenarios, tags for scenarios that don't exist, and duplicates."""
    serve, port, gone = (
        Scenario("web-ui", "Serve"),
        Scenario("web-ui", "Port taken"),
        Scenario("web-ui", "Gone"),
    )

    problems = check(specs=[serve, port, port], tags=[(serve, "a.py:1"), (gone, "b.py:2")])

    assert problems == [
        "web-ui: Port taken: scenario named twice in its spec",
        "web-ui: Port taken: no test",
        "web-ui: Gone: no such scenario (b.py:2)",
    ]


def test_check_passes_when_all_match() -> None:
    """The check passes when every scenario has a test and every tag a scenario."""
    serve = Scenario("web-ui", "Serve")

    assert check(specs=[serve], tags=[(serve, "a.py:1"), (serve, "b.py:1")]) == []


def test_every_scenario_has_a_test() -> None:
    """Every scenario in openspec/specs has a test, and every tag names one."""
    problems = check(
        specs=spec_scenarios(ROOT / "openspec/specs"), tags=tagged_scenarios(ROOT / "tests")
    )

    assert not problems, "\n".join(problems)
