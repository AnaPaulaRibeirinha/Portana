from datetime import datetime

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import sessionmaker

from app.api.commands import (
    ButtonCommandRequest,
    EmergencyRequest,
    RemoteRetentiveRequest,
    RemoteTimerRequest,
    expire_relay_states,
)
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import PortModel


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


def test_expire_relay_states_closes_only_elapsed_timed_relays() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        session.add_all(
            [
                PortModel(
                    id="expired",
                    name="Expired",
                    direction="entrance",
                    relay_active=True,
                    relay_expires_at=datetime(2026, 12, 11, 10),
                ),
                PortModel(
                    id="active",
                    name="Active",
                    direction="entrance",
                    relay_active=True,
                    relay_expires_at=datetime(2026, 12, 11, 12),
                ),
            ]
        )
        session.commit()

        assert expire_relay_states(session, datetime(2026, 12, 11, 11)) == 1

        expired = session.get(PortModel, "expired")
        active = session.get(PortModel, "active")
        assert expired is not None and expired.relay_active is False
        assert expired.relay_expires_at is None
        assert active is not None and active.relay_active is True

    engine.dispose()
