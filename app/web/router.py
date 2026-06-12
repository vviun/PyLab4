"""Server-rendered frontend routes."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, Response
from pydantic import ValidationError

from app.api.deps import get_auth_service, get_lookup_service, get_settings_dependency
from app.core.config import Settings
from app.core.exceptions import AppException
from app.models.history import LookupHistoryRecordModel
from app.models.user import UserModel
from app.schemas.auth import UserCreate, UserLogin
from app.schemas.geo import IPLookupRequest
from app.services.auth_service import AuthService
from app.services.lookup_service import LookupService
from app.web.deps import clear_access_token_cookie, get_optional_cookie_user, set_access_token_cookie
from app.web.flash import add_flash_message
from app.web.presenters import build_auth_page, build_dashboard_page, build_result_page
from app.web.rendering import format_validation_error, redirect_to, render_form_error, render_template
from app.web.session import clear_last_lookup_result, load_last_lookup_result, store_last_lookup_result

router = APIRouter(include_in_schema=False)


@router.get("/", response_class=HTMLResponse, response_model=None)
async def show_home_page(
    request: Request,
    current_user: Annotated[UserModel | None, Depends(get_optional_cookie_user)],
    lookup_service: Annotated[LookupService, Depends(get_lookup_service)],
    settings: Annotated[Settings, Depends(get_settings_dependency)],
) -> Response:
    """Render the authenticated home page or redirect to login."""

    if current_user is None:
        add_flash_message(request, "info", "Log in to access the IP lookup dashboard.")
        return redirect_to("/login")

    history = await lookup_service.list_history(current_user, limit=settings.frontend_history_limit)
    dashboard_page = build_dashboard_page(
        current_user=current_user,
        history=history,
        history_limit=settings.frontend_history_limit,
        lookup_value="",
        has_latest_result=load_last_lookup_result(request) is not None,
    )
    return render_template(
        request,
        "pages/dashboard.html",
        current_user=current_user,
        dashboard=dashboard_page,
    )


@router.get("/register", response_class=HTMLResponse, response_model=None)
async def show_register_page(
    request: Request,
    current_user: Annotated[UserModel | None, Depends(get_optional_cookie_user)],
) -> Response:
    """Render the registration page for anonymous users."""

    if current_user is not None:
        return redirect_to("/")

    return render_template(
        request,
        "pages/auth.html",
        current_user=None,
        auth_page=build_auth_page("register", username_value=""),
    )


@router.post("/register", response_class=HTMLResponse, response_model=None)
async def submit_register_form(
    request: Request,
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    current_user: Annotated[UserModel | None, Depends(get_optional_cookie_user)],
) -> Response:
    """Handle registration form submissions."""

    if current_user is not None:
        return redirect_to("/")

    auth_page = build_auth_page("register", username_value=username)

    try:
        payload = UserCreate(username=username, password=password)
        await auth_service.register_user(payload)
    except ValidationError as exc:
        return render_form_error(
            request,
            "pages/auth.html",
            current_user=None,
            auth_page=auth_page,
            message=format_validation_error(exc),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except AppException as exc:
        return render_form_error(
            request,
            "pages/auth.html",
            current_user=None,
            auth_page=auth_page,
            message=exc.detail,
            status_code=exc.status_code,
        )

    add_flash_message(request, "success", "Registration complete. You can now log in.")
    return redirect_to("/login")


@router.get("/login", response_class=HTMLResponse, response_model=None)
async def show_login_page(
    request: Request,
    current_user: Annotated[UserModel | None, Depends(get_optional_cookie_user)],
) -> Response:
    """Render the login page for anonymous users."""

    if current_user is not None:
        return redirect_to("/")

    return render_template(
        request,
        "pages/auth.html",
        current_user=None,
        auth_page=build_auth_page("login", username_value=""),
    )


@router.post("/login", response_class=HTMLResponse, response_model=None)
async def submit_login_form(
    request: Request,
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[Settings, Depends(get_settings_dependency)],
    current_user: Annotated[UserModel | None, Depends(get_optional_cookie_user)],
) -> Response:
    """Handle login form submissions and issue an auth cookie."""

    if current_user is not None:
        return redirect_to("/")

    auth_page = build_auth_page("login", username_value=username)

    try:
        payload = UserLogin(username=username, password=password)
        access_token = await auth_service.authenticate_user(payload)
    except ValidationError as exc:
        return render_form_error(
            request,
            "pages/auth.html",
            current_user=None,
            auth_page=auth_page,
            message=format_validation_error(exc),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except AppException as exc:
        return render_form_error(
            request,
            "pages/auth.html",
            current_user=None,
            auth_page=auth_page,
            message=exc.detail,
            status_code=exc.status_code,
        )

    add_flash_message(request, "success", "Logged in successfully.")
    response = redirect_to("/")
    set_access_token_cookie(response, access_token, settings)
    return response


@router.post("/logout", response_model=None)
async def logout_user(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings_dependency)],
) -> Response:
    """Log the current user out by clearing the auth cookie and transient session state."""

    clear_last_lookup_result(request)
    add_flash_message(request, "success", "You have been logged out.")
    response = redirect_to("/login")
    clear_access_token_cookie(response, settings)
    return response


@router.post("/lookup", response_class=HTMLResponse, response_model=None)
async def submit_lookup_form(
    request: Request,
    ip_address: Annotated[str, Form(alias="ip_address")],
    current_user: Annotated[UserModel | None, Depends(get_optional_cookie_user)],
    lookup_service: Annotated[LookupService, Depends(get_lookup_service)],
    settings: Annotated[Settings, Depends(get_settings_dependency)],
) -> Response:
    """Handle authenticated IP lookup submissions from the web UI."""

    if current_user is None:
        add_flash_message(request, "info", "Log in to perform an IP lookup.")
        return redirect_to("/login")

    history = await lookup_service.list_history(current_user, limit=settings.frontend_history_limit)

    try:
        payload = IPLookupRequest(ip=ip_address)
        geolocation = await lookup_service.lookup_ip(str(payload.ip))
        record = await lookup_service.record_lookup(current_user, geolocation)
    except ValidationError as exc:
        return render_form_error(
            request,
            "pages/dashboard.html",
            current_user=current_user,
            dashboard=build_dashboard_page(
                current_user=current_user,
                history=history,
                history_limit=settings.frontend_history_limit,
                lookup_value=ip_address,
                has_latest_result=load_last_lookup_result(request) is not None,
            ),
            message=format_validation_error(exc),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    except AppException as exc:
        return render_form_error(
            request,
            "pages/dashboard.html",
            current_user=current_user,
            dashboard=build_dashboard_page(
                current_user=current_user,
                history=history,
                history_limit=settings.frontend_history_limit,
                lookup_value=ip_address,
                has_latest_result=load_last_lookup_result(request) is not None,
            ),
            message=exc.detail,
            status_code=exc.status_code,
        )

    store_last_lookup_result(
        request,
        geolocation,
        record_id=record.id,
        requested_at=record.requested_at,
    )
    add_flash_message(request, "success", f"Geolocation data loaded for {geolocation.ip_address}.")
    return redirect_to("/result")


@router.get("/result", response_class=HTMLResponse, response_model=None)
async def show_result_page(
    request: Request,
    current_user: Annotated[UserModel | None, Depends(get_optional_cookie_user)],
    lookup_service: Annotated[LookupService, Depends(get_lookup_service)],
) -> Response:
    """Render the latest geolocation lookup result."""

    if current_user is None:
        add_flash_message(request, "info", "Log in to view lookup results.")
        return redirect_to("/login")

    result_state = load_last_lookup_result(request)
    if result_state is None:
        add_flash_message(request, "info", "Run an IP lookup to view a result card.")
        return redirect_to("/")

    related_history = await _load_related_history(
        lookup_service,
        current_user,
        exclude_record_id=result_state.record_id,
    )
    result_page = build_result_page(
        geolocation=result_state.geolocation,
        context_note=(
            f"Latest successful lookup saved on {_format_utc_timestamp(result_state.requested_at)}."
            if result_state.requested_at is not None
            else "Latest successful lookup stored in the current session."
        ),
        related_history=related_history,
        back_href="/",
        back_label="Return to dashboard",
        primary_action_href=f"/history/{result_state.record_id}" if result_state.record_id else None,
        primary_action_label="Open persisted record" if result_state.record_id else None,
    )
    return render_template(
        request,
        "pages/result.html",
        current_user=current_user,
        result_page=result_page,
    )


@router.get("/history/{record_id}", response_class=HTMLResponse, response_model=None)
async def show_history_record_page(
    request: Request,
    record_id: str,
    current_user: Annotated[UserModel | None, Depends(get_optional_cookie_user)],
    lookup_service: Annotated[LookupService, Depends(get_lookup_service)],
) -> Response:
    """Render a persisted history record."""

    if current_user is None:
        add_flash_message(request, "info", "Log in to view saved lookup records.")
        return redirect_to("/login")

    try:
        record = await lookup_service.get_history_record(current_user, record_id)
    except AppException as exc:
        add_flash_message(request, "error", exc.detail)
        return redirect_to("/")

    related_history = await _load_related_history(
        lookup_service,
        current_user,
        exclude_record_id=record.id,
    )
    result_page = build_result_page(
        geolocation=record.geolocation,
        context_note=f"Persisted record stored on {_format_utc_timestamp(record.requested_at)}.",
        related_history=related_history,
        back_href="/",
        back_label="Return to dashboard",
    )
    return render_template(
        request,
        "pages/result.html",
        current_user=current_user,
        result_page=result_page,
    )


def _format_utc_timestamp(value: datetime) -> str:
    """Return a short explicit UTC timestamp label."""

    return value.astimezone(UTC).strftime("%d %b %Y, %H:%M UTC")


async def _load_related_history(
    lookup_service: LookupService,
    current_user: UserModel,
    *,
    exclude_record_id: str | None,
) -> list[LookupHistoryRecordModel]:
    """Return nearby history records without the record currently being shown."""

    recent_history = await lookup_service.list_history(current_user, limit=4)
    return [record for record in recent_history if record.id != exclude_record_id][:3]
