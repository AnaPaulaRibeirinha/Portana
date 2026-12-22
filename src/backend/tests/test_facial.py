from sqlalchemy.orm import sessionmaker
from starlette.requests import Request

from app.api.facial import (
    facial_device_is_alive,
    facial_session_is_valid,
    receive_facial_report,
    receive_facial_auth_result,
)
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import PortModel


def test_facial_auth_result_returns_controller_acknowledgement() -> None:
    response = receive_facial_auth_result(
        {"credential_id": "credential-1", "authorized": True}
    )

    assert response == {
        "success": True,
        "status_code": 200,
        "message": "Auth result stored.",
        "data": None,
        "debug": None,
    }


def test_control_id_facial_heartbeat_returns_empty_success() -> None:
    response = facial_device_is_alive(7)

    assert response.status_code == 200
    assert response.body == b""


def test_control_id_facial_session_is_valid() -> None:
    assert facial_session_is_valid(7) == {"session_is_valid": True}


def _request_from_host(host: str) -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v2/facial/report/7",
            "client": (host, 8080),
            "headers": [],
        }
    )


def test_facial_report_accepts_registered_device_ip() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        session.add(
            PortModel(
                id="port-1",
                name="Facial gate",
                direction="entrance",
                wiegand_number=7,
                network_address="10.0.0.7",
            )
        )
        session.commit()

        response = receive_facial_report(7, _request_from_host("10.0.0.7"), session)

    assert response["success"] is True
    assert response["message"] == "Access event published."
    engine.dispose()


def test_facial_report_rejects_unregistered_source_ip() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        session.add(
            PortModel(
                id="port-1",
                name="Facial gate",
                direction="entrance",
                wiegand_number=7,
                network_address="10.0.0.7",
            )
        )
        session.commit()

        response = receive_facial_report(7, _request_from_host("10.0.0.8"), session)

    assert response.status_code == 403
    engine.dispose()
