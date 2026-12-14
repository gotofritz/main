"""The installed package and its metadata."""

import tomllib
from pathlib import Path

import miyagi

PYPROJECT = Path(__file__).parents[1] / "pyproject.toml"


def test_version_is_the_one_in_pyproject() -> None:
    """`miyagi.__version__` reads the installed metadata, which comes from pyproject.toml."""
    project = tomllib.loads(PYPROJECT.read_text())["project"]

    assert miyagi.__version__ == project["version"]
