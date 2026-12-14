from app.api.facial import receive_facial_auth_result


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
