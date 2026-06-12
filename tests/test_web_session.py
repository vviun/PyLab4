from datetime import UTC, datetime
from types import SimpleNamespace

from app.models.history import GeolocationResultModel
from app.web.session import clear_last_lookup_result, load_last_lookup_result, store_last_lookup_result


def _make_request():
    return SimpleNamespace(session={})


def test_store_and_load_last_lookup_result() -> None:
    request = _make_request()
    geolocation = GeolocationResultModel(
        ip_address="8.8.8.8",
        country="United States",
        region="California",
        city="Mountain View",
        latitude=37.386,
        longitude=-122.0838,
        timezone="America/Los_Angeles",
        isp="Google LLC",
        provider_payload={"ip": "8.8.8.8"},
    )

    store_last_lookup_result(
        request,
        geolocation,
        record_id="record-123",
        requested_at=datetime(2026, 4, 4, 12, 0, tzinfo=UTC),
    )
    state = load_last_lookup_result(request)

    assert state is not None
    assert state.record_id == "record-123"
    assert state.geolocation.ip_address == "8.8.8.8"


def test_invalid_session_payload_is_cleared() -> None:
    request = _make_request()
    request.session["last_lookup_result"] = {"bad": "payload"}

    state = load_last_lookup_result(request)

    assert state is None
    assert request.session == {}


def test_clear_last_lookup_result_removes_session_value() -> None:
    request = _make_request()
    request.session["last_lookup_result"] = {"some": "value"}

    clear_last_lookup_result(request)

    assert request.session == {}
