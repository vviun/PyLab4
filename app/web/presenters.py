"""Frontend presenters that convert domain models into template-friendly content."""

from __future__ import annotations

import ipaddress
import json
from datetime import UTC, datetime

from app.models.history import GeolocationResultModel, LookupHistoryRecordModel
from app.models.user import UserModel
from app.web.view_models import (
    AuthFeatureViewModel,
    AuthPageViewModel,
    DashboardPageViewModel,
    DetailItemViewModel,
    DetailSectionViewModel,
    HistoryRowViewModel,
    InsightCardViewModel,
    MetricCardViewModel,
    QuickActionViewModel,
    ResultPageViewModel,
)


def build_dashboard_page(
    *,
    current_user: UserModel,
    history: list[LookupHistoryRecordModel],
    history_limit: int,
    lookup_value: str,
    has_latest_result: bool,
) -> DashboardPageViewModel:
    """Prepare the dashboard view from recent history records."""

    history_rows = tuple(_build_history_row(record) for record in history)
    latest_record = history[0] if history else None
    distinct_countries = len({record.geolocation.country for record in history})

    metrics = (
        MetricCardViewModel(
            label="Recent records",
            value=str(len(history)),
            caption=f"Up to {history_limit} persisted MongoDB lookups.",
        ),
        MetricCardViewModel(
            label="Latest timezone",
            value=latest_record.geolocation.timezone if latest_record else "Awaiting data",
            caption="Normalized directly from the upstream response.",
        ),
        MetricCardViewModel(
            label="Coverage",
            value=str(distinct_countries),
            caption="Distinct countries represented in the current history window.",
        ),
        MetricCardViewModel(
            label="Authenticated user",
            value=current_user.username,
            caption="Protected dashboard access is scoped to the signed-in account.",
        ),
    )

    insights = (
        InsightCardViewModel(
            title="Latest location",
            value=_build_location_label(latest_record.geolocation) if latest_record else "No saved lookups yet",
            description="Most recent resolved place composed from city, region, and country fields.",
        ),
        InsightCardViewModel(
            title="Last saved request",
            value=_format_timestamp(latest_record.requested_at) if latest_record else "Pending first successful lookup",
            description="All timestamps are shown in UTC to avoid ambiguity across environments.",
        ),
        InsightCardViewModel(
            title="Latest provider",
            value=latest_record.geolocation.isp if latest_record else "No provider recorded yet",
            description="Network metadata is normalized and persisted together with every lookup.",
        ),
    )

    workflow_points = (
        "Server-rendered forms keep the interaction flow deterministic and easy to validate.",
        "Recent history exposes both the normalized result and the exact moment it was stored.",
        "Every successful lookup is available immediately as a session result and as a persisted record.",
    )

    lookup_examples = (
        QuickActionViewModel(
            label="Google DNS",
            value="8.8.8.8",
            description="Popular IPv4 sample",
        ),
        QuickActionViewModel(
            label="Cloudflare",
            value="1.1.1.1",
            description="Fast IPv4 sample",
        ),
        QuickActionViewModel(
            label="Google IPv6",
            value="2001:4860:4860::8888",
            description="Valid IPv6 sample",
        ),
    )

    return DashboardPageViewModel(
        eyebrow="Protected geolocation workspace",
        title="Inspect, store, and revisit IP geolocation results through one coherent workflow.",
        description=(
            "Use the lookup console to validate an IPv4 or IPv6 address, persist the normalized "
            "response, and review prior requests without leaving the authenticated dashboard."
        ),
        lookup_value=lookup_value,
        lookup_hint="Accepted formats: public IPv4 and IPv6 addresses. Input is trimmed before validation.",
        history_caption=(
            f"Showing the latest {len(history)} saved records"
            if history
            else "No saved records are available yet"
        ),
        lookup_examples=lookup_examples,
        metrics=metrics,
        insights=insights,
        workflow_points=workflow_points,
        history_rows=history_rows,
        has_latest_result=has_latest_result,
    )


def build_auth_page(mode: str, *, username_value: str) -> AuthPageViewModel:
    """Prepare login or registration page content."""

    if mode == "register":
        return AuthPageViewModel(
            eyebrow="Create workspace access",
            title="Register a clean account for the protected IP research flow.",
            description=(
                "Account creation stays intentionally small: a validated username, a secure password, "
                "and immediate access to the lookup dashboard."
            ),
            form_action="/register",
            submit_label="Create account",
            submit_description="Usernames support letters, numbers, dots, hyphens, and underscores.",
            username_value=username_value,
            username_help="Choose 3 to 50 characters using A-Z, a-z, 0-9, dot, underscore, or hyphen.",
            password_help="Use 8 to 128 characters. A longer passphrase is recommended.",
            alternate_prompt="Already registered?",
            alternate_href="/login",
            alternate_label="Sign in instead",
            features=(
                AuthFeatureViewModel(
                    title="Consistent validation",
                    description="The same Pydantic validation rules power both the API and the web form.",
                ),
                AuthFeatureViewModel(
                    title="Secure session flow",
                    description="Successful login issues an HTTP-only JWT cookie for the protected routes.",
                ),
                AuthFeatureViewModel(
                    title="Minimal onboarding",
                    description="No extra ceremony: create an account and move directly into lookup work.",
                ),
            ),
        )

    return AuthPageViewModel(
        eyebrow="Return to the workspace",
        title="Sign in and continue from the protected geolocation dashboard.",
        description=(
            "Use the same credentials as the API-backed authentication flow. Session state and the latest "
            "lookup result remain available while the cookie is valid."
        ),
        form_action="/login",
        submit_label="Sign in",
        submit_description="Your session is persisted in a secure HTTP-only cookie.",
        username_value=username_value,
        username_help="Enter the username you registered with.",
        password_help="Passwords are verified with bcrypt before a token is issued.",
        alternate_prompt="Need a new account?",
        alternate_href="/register",
        alternate_label="Register here",
        features=(
            AuthFeatureViewModel(
                title="Protected frontend",
                description="Anonymous visitors are redirected until a valid cookie-backed session is available.",
            ),
            AuthFeatureViewModel(
                title="Fast task recovery",
                description="The dashboard restores your latest session result without needing a separate SPA state layer.",
            ),
            AuthFeatureViewModel(
                title="Unified backend",
                description="The web UI and JSON API both reuse the same service and repository boundaries.",
            ),
        ),
    )


def build_result_page(
    *,
    geolocation: GeolocationResultModel,
    context_note: str,
    related_history: list[LookupHistoryRecordModel],
    back_href: str,
    back_label: str,
    primary_action_href: str | None = None,
    primary_action_label: str | None = None,
) -> ResultPageViewModel:
    """Prepare a detailed result page."""

    ip_version = _detect_ip_version(geolocation.ip_address)
    highlight_metrics = (
        MetricCardViewModel(
            label="Resolved location",
            value=_build_location_label(geolocation),
            caption="City, region, and country are normalized into a single readable label.",
        ),
        MetricCardViewModel(
            label="Coordinates",
            value=_format_coordinates(geolocation.latitude, geolocation.longitude),
            caption="Values are preserved exactly enough for an external map handoff.",
        ),
        MetricCardViewModel(
            label="Network profile",
            value=geolocation.isp,
            caption="Provider metadata is carried through to both result and history views.",
        ),
    )

    detail_sections = (
        DetailSectionViewModel(
            title="Regional context",
            description="Human-readable placement fields returned by the geolocation provider.",
            items=(
                DetailItemViewModel(label="Country", value=geolocation.country),
                DetailItemViewModel(label="Region", value=geolocation.region or "Not provided"),
                DetailItemViewModel(label="City", value=geolocation.city or "Not provided"),
                DetailItemViewModel(label="Timezone", value=geolocation.timezone),
            ),
        ),
        DetailSectionViewModel(
            title="Network metadata",
            description="Technical identifiers preserved from the normalized lookup response.",
            items=(
                DetailItemViewModel(label="IP address", value=geolocation.ip_address, monospace=True),
                DetailItemViewModel(label="IP version", value=ip_version),
                DetailItemViewModel(label="ISP / organization", value=geolocation.isp),
            ),
        ),
        DetailSectionViewModel(
            title="Coordinate output",
            description="Latitude and longitude are also exposed as a direct external map handoff.",
            items=(
                DetailItemViewModel(label="Latitude", value=f"{geolocation.latitude:.6f}", monospace=True),
                DetailItemViewModel(label="Longitude", value=f"{geolocation.longitude:.6f}", monospace=True),
                DetailItemViewModel(
                    label="Map link",
                    value="Open coordinates in OpenStreetMap",
                    href=_build_map_url(geolocation.latitude, geolocation.longitude),
                ),
            ),
        ),
    )

    return ResultPageViewModel(
        eyebrow="Lookup detail",
        title=geolocation.ip_address,
        description="Detailed view of the normalized IP geolocation response currently available in the workflow.",
        context_note=context_note,
        highlight_metrics=highlight_metrics,
        detail_sections=detail_sections,
        related_history=tuple(_build_history_row(record) for record in related_history),
        provider_payload_json=json.dumps(
            geolocation.provider_payload,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        ),
        back_href=back_href,
        back_label=back_label,
        primary_action_href=primary_action_href,
        primary_action_label=primary_action_label,
    )


def _build_history_row(record: LookupHistoryRecordModel) -> HistoryRowViewModel:
    """Convert a history record into a flat table row model."""

    return HistoryRowViewModel(
        id=record.id,
        ip_address=record.ip_address,
        location=_build_location_label(record.geolocation),
        timezone=record.geolocation.timezone,
        isp=record.geolocation.isp,
        coordinates=_format_coordinates(
            record.geolocation.latitude,
            record.geolocation.longitude,
        ),
        requested_at_label=_format_timestamp(record.requested_at),
        requested_at_iso=record.requested_at.astimezone(UTC).isoformat(),
    )


def _build_location_label(geolocation: GeolocationResultModel) -> str:
    """Build a compact location label from geolocation fields."""

    parts = [geolocation.city, geolocation.region, geolocation.country]
    return " • ".join(part for part in parts if part) or "Location unavailable"


def _format_timestamp(value: datetime) -> str:
    """Format timestamps in an explicit UTC representation."""

    return value.astimezone(UTC).strftime("%d %b %Y, %H:%M UTC")


def _format_coordinates(latitude: float, longitude: float) -> str:
    """Format coordinates for compact display."""

    return f"{latitude:.4f}, {longitude:.4f}"


def _build_map_url(latitude: float, longitude: float) -> str:
    """Build an OpenStreetMap link for the current coordinates."""

    return (
        "https://www.openstreetmap.org/"
        f"?mlat={latitude:.6f}&mlon={longitude:.6f}#map=8/{latitude:.6f}/{longitude:.6f}"
    )


def _detect_ip_version(ip_address: str) -> str:
    """Detect the IP version for display purposes."""

    try:
        return f"IPv{ipaddress.ip_address(ip_address).version}"
    except ValueError:
        return "Unknown"
