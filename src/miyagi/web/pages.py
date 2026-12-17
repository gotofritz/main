"""The pages, and what every endpoint shares: a Ctx per request, errors, templates."""

import functools
from collections.abc import Callable
from pathlib import Path
from typing import Any

from markdown_it import MarkdownIt
from markupsafe import Markup
from starlette.datastructures import FormData
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from starlette.routing import Route
from starlette.templating import Jinja2Templates

from miyagi import MiyagiError
from miyagi.clock import local
from miyagi.durations import format_duration
from miyagi.services import OUTCOMES, Ctx, catalogue, log, open_ctx, schedule, sessions

TEMPLATES = Jinja2Templates(directory=Path(__file__).parent / "templates")
MARKDOWN = MarkdownIt("commonmark", {"html": False})
TEMPLATES.env.filters["markdown"] = lambda text: Markup(MARKDOWN.render(text))  # raw HTML is off
TEMPLATES.env.filters["duration"] = format_duration
TEMPLATES.env.filters["when"] = lambda moment: local(moment).strftime("%Y-%m-%d %H:%M")

Handler = Callable[[Request, Ctx, FormData], Response]


def render(
    request: Request, ctx: Ctx, name: str, context: dict[str, Any] | None = None, status: int = 200
) -> Response:
    """A page, with the active attempt and any warnings."""
    return TEMPLATES.TemplateResponse(
        request,
        name,
        {
            "status": sessions.status(ctx),
            "warnings": ctx.warnings,
            "outcomes": OUTCOMES,
            **(context or {}),
        },
        status_code=status,
    )


def redirect(path: str) -> Response:
    """After a change, show a page."""
    return RedirectResponse(path, status_code=303)


def endpoint(handler: Handler) -> Callable[[Request], Any]:
    """Open the instance for one request; show a refusal as an error page."""

    @functools.wraps(handler)
    async def wrapped(request: Request) -> Response:
        form = await request.form() if request.method == "POST" else FormData()
        state = request.app.state
        ctx = open_ctx(state.instance, state.clock, run_tests=state.run_tests)
        try:
            return handler(request, ctx, form)
        except MiyagiError as error:
            return render(request, ctx, "error.html", {"message": str(error)}, status=400)
        finally:
            ctx.conn.close()

    return wrapped


def address(request: Request) -> str:
    """The kata address in the path."""
    return f"{request.path_params['skillset']}/{request.path_params['name']}"


@endpoint
def home(request: Request, ctx: Ctx, _: FormData) -> Response:
    """The kata tree with summaries and schedule."""
    return render(request, ctx, "home.html", {"views": catalogue.overview(ctx)})


@endpoint
def kata(request: Request, ctx: Ctx, _: FormData) -> Response:
    """A kata: details, steps, history and forms."""
    view = catalogue.kata_view(ctx, address(request))
    runs = log.history(ctx, view.kata.address, limit=None)
    return render(request, ctx, "kata.html", {"view": view, "runs": runs})


@endpoint
def upcoming(request: Request, ctx: Ctx, _: FormData) -> Response:
    """What to practise next."""
    return render(request, ctx, "next.html", {"found": schedule.what_next(ctx, limit=20)})


@endpoint
def history(request: Request, ctx: Ctx, _: FormData) -> Response:
    """The log, optionally for a skillset or kata."""
    selector = request.query_params.get("selector") or None
    runs = log.history(ctx, selector, limit=None)
    return render(request, ctx, "log.html", {"runs": runs, "selector": selector or ""})


@endpoint
def attempt(request: Request, ctx: Ctx, _: FormData) -> Response:
    """The active attempt with its rendered prompt and controls, and the parked ones."""
    status = sessions.status(ctx)
    prompt = None
    if status.active is not None:
        active = status.active
        prompt = sessions.current_prompt(ctx.kata(active.address), active).text
    return render(request, ctx, "attempt.html", {"prompt": prompt})


@endpoint
def status_fragment(request: Request, ctx: Ctx, _: FormData) -> Response:
    """The active-attempt banner, polled by every page."""
    return render(request, ctx, "_status.html")


@endpoint
def new_form(request: Request, ctx: Ctx, _: FormData) -> Response:
    """The form to create a kata."""
    return render(request, ctx, "new.html")


ROUTES = [
    Route("/", home),
    Route("/kata/{skillset}/{name}", kata),
    Route("/next", upcoming),
    Route("/log", history),
    Route("/attempt", attempt),
    Route("/status", status_fragment),
    Route("/new", new_form),
]
