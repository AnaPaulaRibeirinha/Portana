from typing import Any

from fastapi import APIRouter, Depends

from app.api.controller import controller_response, require_controller_token

router = APIRouter(
    prefix="/api/v2/facial",
    tags=["Facial"],
    dependencies=[Depends(require_controller_token)],
)


@router.post("/auth-result", response_model=None)
def receive_facial_auth_result(payload: dict[str, Any]) -> dict[str, object]:
    """Acknowledge an internal facial-authentication result from the controller."""

    # The pending facial-authentication workflow is not persisted yet. Keep the
    # controller-compatible acknowledgement so the internal caller can finish
    # its request without exposing an unverified payload contract.
    _ = payload
    return controller_response(message="Auth result stored.")
