from datetime import datetime

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.commands import expire_relay_states
from app.api.controller import controller_response, require_controller_token
from app.config import get_settings
from app.infrastructure.database import get_db
from app.infrastructure.models import PortModel

router = APIRouter(
    prefix=f"{get_settings().controller_api_prefix}/ports",
    tags=["controller ports"],
    dependencies=[Depends(require_controller_token)],
)


def _port_payload(port: PortModel) -> dict[str, object]:
    direction = {
        "entrance": "Entrance",
        "exit": "Exit",
        "bidirectional": "Both",
    }.get(port.direction, port.direction)
    return {
        "id": port.id,
        "name": port.name,
        "local_id": port.location_id,
        "direction": direction,
        "is_enable": port.active,
        "network_address": port.network_address,
        "wiegand_number": port.wiegand_number,
        "open_time": port.open_time,
        "door_state": "Open" if port.relay_active or port.auxiliary_relay_active else "Close",
        "relay_active": port.relay_active,
        "auxiliary_relay_active": port.auxiliary_relay_active,
        "relay_expires_at": port.relay_expires_at.isoformat() if port.relay_expires_at else None,
    }


def _not_found(port_id: str) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=controller_response(
            message=f"Port with id '{port_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        ),
    )


@router.get("/")
def list_controller_ports(session: Session = Depends(get_db)) -> dict[str, object]:
    expire_relay_states(session, datetime.now())
    ports = session.scalars(select(PortModel).order_by(PortModel.name)).all()
    return controller_response(
        message="Ports listed successfully.",
        data=[_port_payload(port) for port in ports],
    )


@router.get("/{port_id}", response_model=None)
def get_controller_port(
    port_id: str,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    expire_relay_states(session, datetime.now())
    port = session.get(PortModel, port_id)
    if port is None:
        return _not_found(port_id)
    return controller_response(
        message="Port retrieved successfully.",
        data=_port_payload(port),
    )
