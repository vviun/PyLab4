from datetime import UTC, datetime

from app.models.history import GeolocationResultModel, LookupHistoryRecordModel
from app.models.user import UserModel
from app.web.presenters import build_auth_page, build_dashboard_page, build_result_page


def _make_geolocation(ip_address: str = "8.8.8.8") -> GeolocationResultModel:
    return GeolocationResultModel(
        ip_address=ip_address,
        country="United States",
        region="California",
        city="Mountain View",
        latitude=37.386,
        longitude=-122.0838,
        timezone="America/Los_Angeles",
        isp="Google LLC",
        provider_payload={"ip": ip_address, "country": "United States"},
    )


def _make_record(record_id: str = "record-1") -> LookupHistoryRecordModel:
    return LookupHistoryRecordModel(
        id=record_id,
        user_id="user-1",
        username="student",
        ip_address="8.8.8.8",
        requested_at=datetime(2026, 4, 4, 12, 0, tzinfo=UTC),
        geolocation=_make_geolocation(),
    )


def test_build_dashboard_page_flattens_history_into_rows() -> None:
    page = build_dashboard_page(
        current_user=UserModel(
            id="user-1",
            username="student",
            hashed_password="hashed",
            created_at=datetime(2026, 4, 4, 10, 0, tzinfo=UTC),
        ),
        history=[_make_record()],
        history_limit=8,
        lookup_value=" 8.8.8.8 ",
        has_latest_result=True,
    )

    assert page.metrics[0].value == "1"
    assert page.history_rows[0].location == "Mountain View • California • United States"
    assert page.has_latest_result is True


def test_build_auth_page_returns_mode_specific_copy() -> None:
    login_page = build_auth_page("login", username_value="student")
    register_page = build_auth_page("register", username_value="")

    assert login_page.submit_label == "Sign in"
    assert register_page.form_action == "/register"


def test_build_result_page_adds_map_action_and_related_records() -> None:
    page = build_result_page(
        geolocation=_make_geolocation("2001:4860:4860::8888"),
        context_note="Persisted record stored on 04 Apr 2026, 12:00 UTC.",
        related_history=[_make_record("record-2")],
        back_href="/",
        back_label="Return to dashboard",
    )

    map_link = page.detail_sections[2].items[2].href

    assert page.title == "2001:4860:4860::8888"
    assert "openstreetmap.org" in str(map_link)
    assert page.related_history[0].id == "record-2"
