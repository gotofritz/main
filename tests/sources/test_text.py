"""Reading a source: text files, stdin, the size limit and unsupported kinds."""

import io
from pathlib import Path

import pytest

from miyagi import MiyagiError
from miyagi.sources import read_source
from miyagi.sources.text import FileSource, StdinSource, check_size


@pytest.mark.parametrize("name", ["notes.md", "notes.txt", "notes.markdown"])
def test_a_text_or_markdown_file_is_read_as_is(tmp_path: Path, name: str) -> None:
    """A file's text is the source; its name is the title and its path the origin."""
    path = tmp_path / name
    path.write_text("# Closures\n\nThey remember.\n")

    source = read_source(str(path), stdin=io.StringIO())

    assert source.text == "# Closures\n\nThey remember.\n"
    assert source.title == path.stem
    assert source.origin == str(path)


def test_dash_reads_stdin() -> None:
    """`-` is stdin."""
    source = read_source("-", stdin=io.StringIO("some notes"))

    assert (source.text, source.origin) == ("some notes", "stdin")


@pytest.mark.parametrize(
    "ref",
    [
        "talk.mp4",
        "ftp://example.com/notes.txt",
        "https://www.youtube.com/watch?v=abc",
        "https://youtu.be/abc",
        "https://vimeo.com/123",
        "https://example.com/talk.mp4",
    ],
)
def test_unsupported_sources_are_refused_with_the_kinds(tmp_path: Path, ref: str) -> None:
    """Video and other kinds are refused, listing what is supported."""
    (tmp_path / "talk.mp4").write_bytes(b"\0")

    with pytest.raises(
        MiyagiError, match=r"unsupported source .*text or Markdown file.*stdin.*URL"
    ):
        read_source(ref if "://" in ref else str(tmp_path / ref), stdin=io.StringIO())


def test_a_missing_file_is_named(tmp_path: Path) -> None:
    """A path that does not exist says so."""
    with pytest.raises(MiyagiError, match="no such file"):
        read_source(str(tmp_path / "nope.md"), stdin=io.StringIO())


def test_text_over_the_limit_is_refused_not_cut() -> None:
    """Too much text is refused with its size and the limit."""
    with pytest.raises(MiyagiError, match="12 characters, over the limit of 10"):
        check_size("x" * 12, origin="stdin", limit=10)
    assert check_size("x" * 10, origin="stdin", limit=10) == "x" * 10


def test_sources_say_what_they_accept(tmp_path: Path) -> None:
    """Each source kind recognises its own references."""
    assert StdinSource(io.StringIO()).accepts("-")
    assert not StdinSource(io.StringIO()).accepts("notes.md")
    assert FileSource().accepts("notes.md")
    assert not FileSource().accepts("https://example.com/notes.md")
