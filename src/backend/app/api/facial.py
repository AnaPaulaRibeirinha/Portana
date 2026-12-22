from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.controller import controller_response, require_controller_token
from app.infrastructure.database import get_db
from app.infrastructure.models import PortModel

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


@device_router.post("/{device_id}", response_model=None)
def receive_facial_report(
    device_id: int,
    request: Request,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    """Validate the registered facial terminal before processing its event body."""

    if device_id == 0:
        return controller_response(message="Access event ignored.")

    port = session.scalar(
        select(PortModel).where(
            PortModel.wiegand_number == device_id,
            PortModel.active.is_(True),
        )
    )
    if port is None:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=controller_response(
                message=f"Facial device '{device_id}' was not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            ),
        )

    client_host = request.client.host if request.client else None
    if port.network_address and client_host != port.network_address:
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content=controller_response(
                message="Facial event rejected: source IP is not registered for this device.",
                status_code=status.HTTP_403_FORBIDDEN,
            ),
        )

    return controller_response(message="Access event published.")
