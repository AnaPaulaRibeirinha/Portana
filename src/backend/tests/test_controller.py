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
