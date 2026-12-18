"""Match OpenSpec scenarios to the tests tagged with them.

A spec scenario is a `#### Scenario: <name>` line in
`openspec/specs/<capability>/spec.md`. A test covers it with
`@pytest.mark.scenario("<capability>", "<name>")`, found by reading the test
files' syntax trees, so a partial test run cannot hide a missing tag.
"""

import ast
import re
from collections import Counter
from pathlib import Path
from typing import NamedTuple

SCENARIO = re.compile(r"^#### Scenario:\s*(.+?)\s*$", re.MULTILINE)


class Scenario(NamedTuple):
    """One scenario of one capability."""

    capability: str
    name: str

    def __str__(self) -> str:
        """`capability: name`, as problems name it."""
        return f"{self.capability}: {self.name}"


def spec_scenarios(specs_dir: Path) -> list[Scenario]:
    """Every scenario of every `<capability>/spec.md` under `specs_dir`, in file order."""
    return [
        Scenario(spec.parent.name, name)
        for spec in sorted(specs_dir.glob("*/spec.md"))
        for name in SCENARIO.findall(spec.read_text())
    ]


def _is_scenario_mark(node: ast.expr) -> bool:
    """`pytest.mark.scenario`."""
    return (
        isinstance(node, ast.Attribute)
        and node.attr == "scenario"
        and isinstance(node.value, ast.Attribute)
        and node.value.attr == "mark"
        and isinstance(node.value.value, ast.Name)
        and node.value.value.id == "pytest"
    )


def tagged_scenarios(tests_dir: Path) -> list[tuple[Scenario, str]]:
    """Every `pytest.mark.scenario(capability, name)` in a `test_*.py`, with where it is."""
    tags = []
    for path in sorted(tests_dir.rglob("test_*.py")):
        where = path.relative_to(tests_dir).as_posix()
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and _is_scenario_mark(node.func):
                capability, name = (ast.literal_eval(arg) for arg in node.args)
                tags.append((Scenario(capability, name), f"{where}:{node.lineno}"))
    return sorted(tags, key=lambda tag: (tag[1].split(":")[0], int(tag[1].split(":")[1])))


def check(*, specs: list[Scenario], tags: list[tuple[Scenario, str]]) -> list[str]:
    """What is wrong: scenarios named twice, scenarios with no test, tags with no scenario."""
    tagged = {scenario for scenario, _ in tags}
    known = set(specs)
    twice = [s for s, n in Counter(specs).items() if n > 1]
    return [
        *(f"{s}: scenario named twice in its spec" for s in twice),
        *(f"{s}: no test" for s in dict.fromkeys(specs) if s not in tagged),
        *(f"{s}: no such scenario ({where})" for s, where in tags if s not in known),
    ]
