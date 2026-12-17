"""The local web UI: server-rendered pages over the same services as the CLI."""

from pathlib import Path

from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles

from miyagi.clock import Clock, SystemClock
from miyagi.instance import Instance
from miyagi.services import TestRunner
from miyagi.web import attempts, forms, pages


def create_app(
    instance: Instance, *, clock: Clock | None = None, run_tests: TestRunner | None = None
) -> Starlette:
    """The app for one instance."""
    static = StaticFiles(directory=Path(__file__).parent / "static")
    app = Starlette(
        routes=[*pages.ROUTES, *attempts.ROUTES, *forms.ROUTES, Mount("/static", static)]
    )
    app.state.instance = instance
    app.state.clock = clock or SystemClock()
    app.state.run_tests = run_tests
    return app
