"""Fakes shared by tests that need their type, not only a fixture."""

from pathlib import Path


class FakeTests:
    """Stands in for running the practiser's tests: records each run, answers `code`."""

    def __init__(self, code: int = 0) -> None:
        self.code = code
        self.runs: list[tuple[str, Path]] = []

    def __call__(self, command: str, cwd: Path) -> int:
        """Record the command and folder; answer the set exit status."""
        self.runs.append((command, cwd))
        return self.code
