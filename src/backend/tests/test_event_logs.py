from datetime import datetime

from sqlalchemy.orm import sessionmaker

from app.api.event_logs import get_event_log, list_event_logs
from app.domain.access import AccessDecision
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import AccessAttemptModel, LocationModel, PortModel, UserModel


def test_event_log_list_uses_controller_envelope_and_pagination() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        location = LocationModel(id="local-1", name="Main local")
        port = PortModel(id="port-1", name="Main gate", direction="entrance", location=location)
        user = UserModel(
            id="user-1",
            name="Ana",
            email="ana@example.com",
            password_hash="hash",
            role="morador",
        )
        session.add_all(
            [
                location,
                port,
                user,
                AccessAttemptModel(
                    user_id="user-1",
                    access_point="port-1",
                    occurred_at=datetime(2026, 12, 11, 10, 1),
                    decision=AccessDecision.ALLOWED.value,
                    denial_reason="none",
                ),
                AccessAttemptModel(
                    user_id="unknown",
                    access_point="port-1",
                    occurred_at=datetime(2026, 12, 11, 10),
                    decision=AccessDecision.CREDENTIAL_NOT_REGISTERED.value,
                    denial_reason="credential_not_registered",
                ),
            ]
        )
        session.commit()

        response = list_event_logs(limit=1, skip=0, session=session)

    assert response["success"] is True
    assert len(response["data"]) == 1
    assert response["data"][0]["authorized_access"] is True
    assert response["data"][0]["port_name"] == "Main gate"
    engine.dispose()


def test_event_log_returns_controller_not_found_envelope() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        response = get_event_log(999, session=session)

    assert response.status_code == 404
    engine.dispose()
