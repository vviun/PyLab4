"""Helpers for session-backed frontend state."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from fastapi import Request
from pydantic import ValidationError

from app.models.history import GeolocationResultModel

LAST_LOOKUP_RESULT_KEY = "last_lookup_result"


@dataclass(slots=True, frozen=True)
class LookupResultSessionState:
    """Latest lookup stored in the browser session."""

    geolocation: GeolocationResultModel
    record_id: str | None
    requested_at: datetime | None


def store_last_lookup_result(
    request: Request,
    geolocation: GeolocationResultModel,
    *,
    record_id: str | None = None,
    requested_at: datetime | None = None,
) -> None:
    """Persist the most recent lookup in the session."""

    request.session[LAST_LOOKUP_RESULT_KEY] = {
        "geolocation": geolocation.model_dump(mode="json"),
        "record_id": record_id,
        "requested_at": requested_at.isoformat() if requested_at else None,
    }


def load_last_lookup_result(request: Request) -> LookupResultSessionState | None:
    """Return the most recent lookup from the session if it is still valid."""

    payload = request.session.get(LAST_LOOKUP_RESULT_KEY)
    if not isinstance(payload, dict):
        return None

    try:
        geolocation = GeolocationResultModel.model_validate(payload["geolocation"])
        requested_at_value = payload.get("requested_at")
        requested_at = (
            datetime.fromisoformat(str(requested_at_value))
            if requested_at_value
            else None
        )
        record_id = payload.get("record_id")
    except (KeyError, TypeError, ValidationError, ValueError):
        clear_last_lookup_result(request)
        return None

    return LookupResultSessionState(
        geolocation=geolocation,
        record_id=str(record_id) if record_id else None,
        requested_at=requested_at,
    )


def clear_last_lookup_result(request: Request) -> None:
    """Drop the session-backed lookup result."""

    request.session.pop(LAST_LOOKUP_RESULT_KEY, None)
