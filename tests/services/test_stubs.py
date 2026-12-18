"""Python stubs built from a reference with `ast`, no LLM."""

import pytest

from miyagi.services.stubs import python_stub, script_dependencies

REFERENCE = '''\
# /// script
# dependencies = ["httpx"]
# ///
"""Fetch pages."""

import threading
from collections.abc import Iterable

import httpx

Urls = Iterable[str]
TIMEOUT = 5
_local = threading.local()


def session() -> httpx.Client:
    """One client per thread."""
    if not hasattr(_local, "client"):
        _local.client = httpx.Client(timeout=TIMEOUT)
    return _local.client


@staticmethod
async def fetch_all(urls: Urls, *, limit: int = 3) -> list[bytes]:
    return [session().get(u).content for u in urls]


class Pool:
    """A fixed set of workers."""

    size: int = 4

    def __init__(self, size: int) -> None:
        self.size = size

    @property
    def busy(self) -> bool:
        """Whether every worker is taken."""
        return False


if __name__ == "__main__":
    print(fetch_all(["a"]))
'''

EXPECTED = '''\
# /// script
# dependencies = ["httpx"]
# ///
"""Fetch pages."""
import threading
from collections.abc import Iterable
import httpx
Urls = Iterable[str]
TIMEOUT = 5
_local = threading.local()

def session() -> httpx.Client:
    """One client per thread."""
    pass

@staticmethod
async def fetch_all(urls: Urls, *, limit: int=3) -> list[bytes]:
    pass

class Pool:
    """A fixed set of workers."""
    size: int = 4

    def __init__(self, size: int) -> None:
        pass

    @property
    def busy(self) -> bool:
        """Whether every worker is taken."""
        pass
'''


@pytest.mark.scenario("prompt-scaffolding", "Stubs from the reference")
def test_signatures_and_docstrings_stay_bodies_go() -> None:
    """Every def keeps its signature and docstring; variables stay; bodies and main go."""
    assert python_stub(REFERENCE) == EXPECTED


def test_module_level_variables_are_kept() -> None:
    """Every module-level assignment stays, used in a signature or not; other code goes."""
    stub = python_stub(
        "A = int\nB: int = 2\nC, D = 1, 2\nprint(B)\n\ndef f(x: A) -> None:\n    return B\n"
    )

    assert stub is not None
    assert "A = int" in stub
    assert "B: int = 2" in stub
    assert "C, D = (1, 2)" in stub
    assert "print" not in stub


def test_not_python_gives_none() -> None:
    """Source that does not parse gives no stub, so the LLM can try."""
    assert python_stub("def broken(:\n") is None


def test_script_dependencies_come_from_the_pep_723_block() -> None:
    """The `dependencies` of a leading `# /// script` block; none without one."""
    assert script_dependencies(REFERENCE) == ["httpx"]
    assert script_dependencies("import os\n") == []
    assert script_dependencies("# /// script\n# dependencies = [\n#   'a>=1',\n# ]\n# ///\n") == [
        "a>=1"
    ]
