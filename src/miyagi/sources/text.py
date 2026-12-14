"""What a source is, and the plain text ones: a file, or stdin."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, TextIO

from miyagi import MiyagiError

# Characters: more is refused rather than silently cut.
LIMIT = 60_000
TEXT_SUFFIXES = (".md", ".markdown", ".txt", ".text")


@dataclass(frozen=True)
class SourceText:
    """Material to make a kata from."""

    title: str
    text: str
    origin: str
    """Where it came from, recorded in the kata: a path, `stdin` or a URL."""


class Source(Protocol):
    """One kind of source."""

    def accepts(self, ref: str) -> bool:
        """Whether `ref` is this kind's."""
        ...

    def read(self, ref: str) -> SourceText:
        """The text at `ref`."""
        ...


def check_size(text: str, *, origin: str, limit: int = LIMIT) -> str:
    """`text`, unless it is over the limit."""
    if len(text) > limit:
        raise MiyagiError(
            f"{origin} is {len(text)} characters, over the limit of {limit}; "
            "trim it to the part worth practising"
        )
    return text


@dataclass
class StdinSource:
    """`-`: whatever is piped in."""

    stream: TextIO

    def accepts(self, ref: str) -> bool:
        """Only `-`."""
        return ref == "-"

    def read(self, ref: str) -> SourceText:  # noqa: ARG002 - always `-`
        """All of stdin."""
        return SourceText(
            title="notes", text=check_size(self.stream.read(), origin="stdin"), origin="stdin"
        )


class FileSource:
    """A text or Markdown file."""

    def accepts(self, ref: str) -> bool:
        """A path, not a URL, with a text suffix."""
        return "://" not in ref and Path(ref).suffix.lower() in TEXT_SUFFIXES

    def read(self, ref: str) -> SourceText:
        """The file's text, as is."""
        path = Path(ref)
        try:
            text = path.read_text()
        except FileNotFoundError:
            raise MiyagiError(f"no such file {ref}") from None
        except (OSError, UnicodeDecodeError) as error:
            raise MiyagiError(f"cannot read {ref}: {error}") from None
        return SourceText(title=path.stem, text=check_size(text, origin=ref), origin=ref)
