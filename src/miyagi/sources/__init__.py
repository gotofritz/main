"""Sources to generate katas from. A new kind is one more `Source` in `kinds`."""

from typing import TextIO

import httpx2

from miyagi import MiyagiError
from miyagi.sources.text import FileSource, Source, SourceText, StdinSource
from miyagi.sources.web import WebSource

SUPPORTED = (
    "miyagi reads a text or Markdown file (.md, .txt), - for stdin, or an http(s) URL of a web page"
)


def kinds(*, stdin: TextIO, transport: httpx2.BaseTransport | None = None) -> list[Source]:
    """Every source kind, in the order they are tried."""
    return [StdinSource(stdin), FileSource(), WebSource(transport)]


def read_source(
    ref: str, *, stdin: TextIO, transport: httpx2.BaseTransport | None = None
) -> SourceText:
    """The text at `ref`, by the first kind that accepts it."""
    for source in kinds(stdin=stdin, transport=transport):
        if source.accepts(ref):
            return source.read(ref)
    raise MiyagiError(f"unsupported source {ref}: {SUPPORTED}")
