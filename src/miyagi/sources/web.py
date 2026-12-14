"""A web page, article or documentation, reduced to its readable text."""

from urllib.parse import urlsplit

import httpx2
import trafilatura

from miyagi import MiyagiError
from miyagi.sources.text import SourceText, check_size

VIDEO_HOSTS = ("youtube.com", "youtu.be", "vimeo.com")
VIDEO_SUFFIXES = (".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v")
PAGE_TYPES = ("text/html", "application/xhtml+xml", "text/plain")
TIMEOUT_S = 30


class WebSource:
    """An http(s) URL of a page; not a video."""

    def __init__(self, transport: httpx2.BaseTransport | None = None) -> None:
        self._transport = transport

    def accepts(self, ref: str) -> bool:
        """An http(s) URL that is not on a video site or of a video file."""
        url = urlsplit(ref)
        host = url.hostname or ""
        return (
            url.scheme in ("http", "https")
            and bool(host)
            and not any(host == h or host.endswith(f".{h}") for h in VIDEO_HOSTS)
            and not url.path.lower().endswith(VIDEO_SUFFIXES)
        )

    def read(self, ref: str) -> SourceText:
        """Fetch the page and keep its main text, in Markdown."""
        try:
            with httpx2.Client(
                transport=self._transport, follow_redirects=True, timeout=TIMEOUT_S
            ) as client:
                response = client.get(ref, headers={"User-Agent": "miyagi"})
        except httpx2.HTTPError as error:
            raise MiyagiError(f"could not fetch {ref}: {error}") from None
        if response.is_error:
            raise MiyagiError(f"could not fetch {ref}: {response.status_code}")
        kind = response.headers.get("content-type", "").split(";")[0].strip().lower()
        if kind not in PAGE_TYPES:
            raise MiyagiError(f"{ref} is {kind or 'not a page'}, not a web page")
        text = trafilatura.extract(
            response.text, url=ref, output_format="markdown", include_comments=False
        )
        if not text:
            raise MiyagiError(f"found no readable text at {ref}")
        metadata = trafilatura.extract_metadata(response.text)
        title = (metadata.title if metadata else None) or ref
        return SourceText(title=title, text=check_size(text, origin=ref), origin=ref)
