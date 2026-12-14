"""Web pages: fetched, reduced to their readable text."""

import io
from pathlib import Path

import httpx2
import pytest

from miyagi import MiyagiError
from miyagi.sources import read_source

ARTICLE = (Path(__file__).parent / "fixtures" / "article.html").read_text()
URL = "https://example.com/post"


def serve(response: httpx2.Response) -> httpx2.MockTransport:
    """A transport answering every request with `response`."""
    return httpx2.MockTransport(lambda _: response)


def html(text: str, status: int = 200) -> httpx2.Response:
    """An HTML page."""
    return httpx2.Response(status, text=text, headers={"content-type": "text/html; charset=utf-8"})


def test_the_article_text_is_what_is_read() -> None:
    """The article is kept; navigation, ads and footer are not."""
    source = read_source(URL, stdin=io.StringIO(), transport=serve(html(ARTICLE)))

    assert "A closure is a function that remembers" in source.text
    assert "nonlocal count" in source.text
    assert "WIDGETS" not in source.text
    assert "About us" not in source.text
    assert source.origin == URL
    assert "Closures in Python" in source.title


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (html("nope", status=404), "404"),
        (httpx2.Response(200, content=b"\0", headers={"content-type": "video/mp4"}), "video/mp4"),
        (html("<html><body></body></html>"), "no readable text"),
    ],
)
def test_pages_that_cannot_be_read_are_refused(response: httpx2.Response, message: str) -> None:
    """Errors, non-pages and empty pages are refused."""
    with pytest.raises(MiyagiError, match=message):
        read_source(URL, stdin=io.StringIO(), transport=serve(response))


def test_an_unreachable_site_is_named() -> None:
    """A network failure is a one-line reason."""

    def handler(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("refused")

    with pytest.raises(MiyagiError, match=f"could not fetch {URL}"):
        read_source(URL, stdin=io.StringIO(), transport=httpx2.MockTransport(handler))
