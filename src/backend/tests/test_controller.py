import json

from sqlalchemy.orm import sessionmaker

from app.api.controller import ControllerTokenRequest, controller_token
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import UserModel
from app.infrastructure.security import hash_password
from app.api.controller import controller_response


def test_controller_response_matches_garen_envelope() -> None:
    response = controller_response(message="Pong.", data={"version": "2.0.0"})

    assert response == {
        "success": True,
        "status_code": 200,
        "message": "Pong.",
        "data": {"version": "2.0.0"},
        "debug": None,
    }


def test_controller_response_marks_errors_as_unsuccessful() -> None:
    response = controller_response(message="Invalid request.", status_code=400)

    assert response["success"] is False
    assert response["status_code"] == 400


def test_controller_token_uses_portana_user_credentials() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        session.add(
            UserModel(
                id="user-1",
                name="Controller Admin",
                email="admin@example.com",
                password_hash=hash_password("secret-password"),
                role="admin",
                active=True,
            )
        )
        session.commit()

        response = controller_token(
            ControllerTokenRequest(login="ADMIN@example.com", password="secret-password"),
            session,
        )

    assert isinstance(response, dict)
    assert response["success"] is True
    assert response["data"]["token"]
    engine.dispose()


def test_controller_token_rejects_invalid_credentials_with_envelope() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        response = controller_token(
            ControllerTokenRequest(login="missing@example.com", password="wrong-password"),
            session,
        )

    assert response.status_code == 401
    assert json.loads(response.body)["message"] == "Invalid login or password."
    engine.dispose()
