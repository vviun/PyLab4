"""Shared rendering helpers for the server-rendered frontend."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.web.flash import FlashMessage, consume_flash_messages

templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "templates"))


def render_template(
    request: Request,
    template_name: str,
    status_code: int = status.HTTP_200_OK,
    flash_messages: list[FlashMessage] | None = None,
    **context: Any,
) -> HTMLResponse:
    """Render a template with the common request context."""

    messages = consume_flash_messages(request)
    if flash_messages:
        messages.extend(flash_messages)

    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context={
            "request": request,
            "flash_messages": messages,
            **context,
        },
        status_code=status_code,
    )


def render_form_error(
    request: Request,
    template_name: str,
    message: str,
    status_code: int,
    **context: Any,
) -> HTMLResponse:
    """Render a page with a single flash-style error message."""

    return render_template(
        request,
        template_name,
        status_code=status_code,
        flash_messages=[{"category": "error", "message": message}],
        **context,
    )


def redirect_to(path: str) -> RedirectResponse:
    """Build a consistent POST-redirect-GET response."""

    return RedirectResponse(url=path, status_code=status.HTTP_303_SEE_OTHER)


def format_validation_error(exc: ValidationError) -> str:
    """Convert a Pydantic validation error into a concise human-readable string."""

    first_error = exc.errors()[0]
    field_name = str(first_error["loc"][-1]).replace("_", " ").capitalize()
    return f"{field_name}: {first_error['msg']}"
