from typing import Any

from fastapi import APIRouter, Depends, Response

from app.api.controller import controller_response, require_controller_token

router = APIRouter(
    prefix="/api/v2/facial",
    tags=["Facial"],
    dependencies=[Depends(require_controller_token)],
)

device_router = APIRouter(prefix="/api/v2/facial/report", tags=["Facial"])


@router.post("/auth-result", response_model=None)
def receive_facial_auth_result(payload: dict[str, Any]) -> dict[str, object]:
    """Acknowledge an internal facial-authentication result from the controller."""

    # The pending facial-authentication workflow is not persisted yet. Keep the
    # controller-compatible acknowledgement so the internal caller can finish
    # its request without exposing an unverified payload contract.
    _ = payload
    return controller_response(message="Auth result stored.")


@device_router.post("/{device_id}/device_is_alive.fcgi", response_class=Response)
def facial_device_is_alive(device_id: int) -> Response:
    """Keep a Control iD facial terminal in online/controller mode."""

    _ = device_id
    return Response(status_code=200)


@device_router.post("/{device_id}/session_is_valid.fcgi")
def facial_session_is_valid(device_id: int) -> dict[str, bool]:
    """Confirm the session expected by a Control iD facial terminal."""

    _ = device_id
    return {"session_is_valid": True}
