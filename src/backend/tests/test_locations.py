import pytest
from pydantic import ValidationError

from app.api.locations import LocationCreateRequest, PortCreateRequest
from app.domain.access import AccessDirection


def test_location_request_accepts_capacity_and_anti_passback() -> None:
    request = LocationCreateRequest(
        name="Garagem",
        max_capacity=40,
        anti_passback_enabled=True,
    )

    assert request.max_capacity == 40
    assert request.anti_passback_enabled is True


def test_location_request_rejects_non_positive_capacity() -> None:
    with pytest.raises(ValidationError, match="max_capacity"):
        LocationCreateRequest(name="Garagem", max_capacity=0)


def test_port_request_defaults_to_bidirectional() -> None:
    request = PortCreateRequest(name="Portão principal")

    assert request.direction is AccessDirection.BIDIRECTIONAL
