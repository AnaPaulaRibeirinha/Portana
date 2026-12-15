from app.api.facial import (
    facial_device_is_alive,
    facial_session_is_valid,
    receive_facial_auth_result,
)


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
