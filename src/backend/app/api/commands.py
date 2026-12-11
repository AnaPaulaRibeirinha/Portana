from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.controller import controller_response, require_controller_token
from app.config import get_settings
from app.infrastructure.database import get_db
from app.infrastructure.models import PortModel

router = APIRouter(
    prefix=f"{get_settings().controller_api_prefix}/commands",
    tags=["commands"],
    dependencies=[Depends(require_controller_token)],
)


class RemoteTimerRequest(BaseModel):
    port_id: str = Field(min_length=1)
    duration: int | None = Field(default=None, gt=0)
    is_auxiliary: bool = False
    user_id: str | None = None
    event_type: Literal["REMOTE", "OPENING_MANUAL"] = "REMOTE"


class RemoteRetentiveRequest(BaseModel):
    port_id: str = Field(min_length=1)
    is_auxiliary: bool = False
    user_id: str | None = None


class ButtonCommandRequest(BaseModel):
    port_id: str = Field(min_length=1)
    is_auxiliary: bool = False
    user_id: str | None = None


class EmergencyRequest(BaseModel):
    user_id: str | None = None


def expire_relay_states(session: Session, at: datetime) -> int:
    """Close timed relays before processing the next controller command."""

    ports = session.query(PortModel).filter(
        PortModel.relay_expires_at.is_not(None),
        PortModel.relay_expires_at <= at,
        PortModel.relay_active.is_(True) | PortModel.auxiliary_relay_active.is_(True),
    ).all()
    for port in ports:
        port.relay_active = False
        port.auxiliary_relay_active = False
        port.relay_expires_at = None
    if ports:
        session.commit()
    return len(ports)


def _port_not_found(port_id: str) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=controller_response(
            message=f"Port '{port_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        ),
    )


def _find_port(session: Session, port_id: str) -> PortModel | JSONResponse:
    expire_relay_states(session, datetime.now())
    port = session.get(PortModel, port_id)
    if port is None or not port.active:
        return _port_not_found(port_id)
    return port


@router.post("/remote-timer", response_model=None)
def remote_timer(
    request: RemoteTimerRequest,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    port = _find_port(session, request.port_id)
    if isinstance(port, JSONResponse):
        return port

    duration = request.duration or port.open_time
    if duration is None or duration <= 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=controller_response(
                message="Duration must be greater than zero or the port must have an open time.",
                status_code=status.HTTP_400_BAD_REQUEST,
            ),
        )

    port.relay_active = not request.is_auxiliary
    port.auxiliary_relay_active = request.is_auxiliary
    port.relay_expires_at = datetime.now() + timedelta(seconds=duration)
    session.commit()
    return controller_response(message="Remote command sent successfully.")


@router.post("/remote-retentive/activate", response_model=None)
def activate_remote_retentive(
    request: RemoteRetentiveRequest,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    port = _find_port(session, request.port_id)
    if isinstance(port, JSONResponse):
        return port
    port.relay_active = not request.is_auxiliary
    port.auxiliary_relay_active = request.is_auxiliary
    port.relay_expires_at = None
    session.commit()
    return controller_response(message="Retentive relay activated successfully.")


@router.post("/remote-retentive/deactivate", response_model=None)
def deactivate_remote_retentive(
    request: RemoteRetentiveRequest,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    port = _find_port(session, request.port_id)
    if isinstance(port, JSONResponse):
        return port
    port.relay_active = False
    port.auxiliary_relay_active = False
    port.relay_expires_at = None
    session.commit()
    return controller_response(message="Retentive relay deactivated successfully.")


@router.post("/button", response_model=None)
def simulate_button(
    request: ButtonCommandRequest,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    port = _find_port(session, request.port_id)
    if isinstance(port, JSONResponse):
        return port

    duration = port.open_time
    if duration is None or duration <= 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=controller_response(
                message="The port has no valid open time.",
                status_code=status.HTTP_400_BAD_REQUEST,
            ),
        )
    port.relay_active = not request.is_auxiliary
    port.auxiliary_relay_active = request.is_auxiliary
    port.relay_expires_at = datetime.now() + timedelta(seconds=duration)
    session.commit()
    return controller_response(message="Button press simulated successfully.")


@router.post("/emergency/activate", response_model=None)
def activate_emergency(
    request: EmergencyRequest | None = None,
    session: Session = Depends(get_db),
) -> dict[str, object]:
    expire_relay_states(session, datetime.now())
    ports = session.query(PortModel).filter(PortModel.active.is_(True)).all()
    for port in ports:
        port.relay_active = True
        port.auxiliary_relay_active = True
        port.relay_expires_at = None
    session.commit()
    return controller_response(
        message="Remote emergency activated successfully.",
        data={"doors": [port.id for port in ports], "aux": [port.id for port in ports], "pgm": []},
    )


@router.post("/emergency/deactivate", response_model=None)
def deactivate_emergency(
    request: EmergencyRequest | None = None,
    session: Session = Depends(get_db),
) -> dict[str, object]:
    expire_relay_states(session, datetime.now())
    ports = session.query(PortModel).filter(PortModel.active.is_(True)).all()
    for port in ports:
        port.relay_active = False
        port.auxiliary_relay_active = False
        port.relay_expires_at = None
    session.commit()
    return controller_response(message="Remote emergency deactivated successfully.")
