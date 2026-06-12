"""Frontend-specific dependencies and helpers."""

from __future__ import annotations

from fastapi import Request
from pydantic import ValidationError

from app.core.config import Settings
from app.core.exceptions import AuthenticationError, RepositoryUnavailableError
from app.core.security import decode_access_token
from app.models.user import UserModel
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenPayload
from app.services.auth_service import AuthService


async def get_optional_cookie_user(
    request: Request,
) -> UserModel | None:
    """Return the authenticated user from the access-token cookie if present."""

    settings: Settings = request.app.state.settings
    token = request.cookies.get(settings.access_token_cookie_name)
    if not token:
        return None

    try:
        payload = decode_access_token(token, settings)
        token_payload = TokenPayload.model_validate(payload)
        if not token_payload.sub:
            return None
        database = request.app.state.mongo.database
        auth_service = AuthService(UserRepository(database), settings)
        return await auth_service.get_user_by_id(token_payload.sub)
    except (AuthenticationError, RepositoryUnavailableError, ValidationError):
        return None


def set_access_token_cookie(response, token: str, settings: Settings) -> None:
    """Set the HTTP-only access-token cookie on a response."""

    max_age = settings.access_token_expire_minutes * 60
    response.set_cookie(
        key=settings.access_token_cookie_name,
        value=token,
        httponly=True,
        max_age=max_age,
        expires=max_age,
        samesite="lax",
        secure=settings.environment == "production",
        path="/",
    )


def clear_access_token_cookie(response, settings: Settings) -> None:
    """Remove the HTTP-only access-token cookie from a response."""

    response.delete_cookie(
        key=settings.access_token_cookie_name,
        path="/",
        samesite="lax",
        secure=settings.environment == "production",
    )
