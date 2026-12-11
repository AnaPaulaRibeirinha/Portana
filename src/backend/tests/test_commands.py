import pytest
from pydantic import ValidationError

from app.api.commands import (
    ButtonCommandRequest,
    EmergencyRequest,
    RemoteRetentiveRequest,
    RemoteTimerRequest,
)


def test_remote_timer_request_accepts_controller_fields() -> None:
    request = RemoteTimerRequest(
        port_id="port-1",
        duration=5,
        is_auxiliary=True,
        event_type="OPENING_MANUAL",
    )

    assert request.duration == 5
    assert request.is_auxiliary is True
    assert request.event_type == "OPENING_MANUAL"


def test_remote_timer_request_rejects_non_positive_duration() -> None:
    with pytest.raises(ValidationError, match="duration"):
        RemoteTimerRequest(port_id="port-1", duration=0)


def test_retentive_request_requires_port() -> None:
    with pytest.raises(ValidationError, match="port_id"):
        RemoteRetentiveRequest()


def test_button_request_accepts_auxiliary_input() -> None:
    request = ButtonCommandRequest(port_id="port-1", is_auxiliary=True)

    assert request.is_auxiliary is True


def test_emergency_body_is_optional() -> None:
    assert EmergencyRequest().user_id is None
