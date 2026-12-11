from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.config import get_settings
from app.domain.access import AccessDirection, UserRole
from app.infrastructure.database import get_db
from app.infrastructure.models import (
    LocationModel,
    PortModel,
    UserLocationModel,
    UserModel,
)

router = APIRouter(
    prefix=f"{get_settings().api_v1_prefix}/locations",
    tags=["locations"],
)


class LocationCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    max_capacity: int | None = Field(default=None, gt=0)
    anti_passback_enabled: bool = False


class LocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    max_capacity: int | None
    current_capacity: int
    anti_passback_enabled: bool


class PortCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    direction: AccessDirection = AccessDirection.BIDIRECTIONAL
    network_address: str | None = Field(default=None, max_length=255)
    open_time: int | None = Field(default=5, gt=0)


class PortResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    direction: AccessDirection
    active: bool
    location_id: str | None
    network_address: str | None
    open_time: int | None


class UserLocationResponse(BaseModel):
    user_id: str
    location_id: str


@router.post(
    "",
    response_model=LocationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
def create_location(
    request: LocationCreateRequest,
    session: Session = Depends(get_db),
) -> LocationModel:
    location = LocationModel(
        id=str(uuid4()),
        name=request.name.strip(),
        max_capacity=request.max_capacity,
        anti_passback_enabled=request.anti_passback_enabled,
    )
    session.add(location)
    session.commit()
    session.refresh(location)
    return location


@router.get(
    "",
    response_model=list[LocationResponse],
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO))],
)
def list_locations(session: Session = Depends(get_db)) -> list[LocationModel]:
    return list(session.scalars(select(LocationModel).order_by(LocationModel.name)).all())


@router.post(
    "/{location_id}/ports",
    response_model=PortResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
def create_port(
    location_id: str,
    request: PortCreateRequest,
    session: Session = Depends(get_db),
) -> PortModel:
    location = session.get(LocationModel, location_id)
    if location is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Local não encontrado")

    port = PortModel(
        id=str(uuid4()),
        name=request.name.strip(),
        direction=request.direction.value,
        network_address=request.network_address,
        open_time=request.open_time,
        location=location,
    )
    session.add(port)
    session.commit()
    session.refresh(port)
    return port


@router.post(
    "/{location_id}/users/{user_id}",
    response_model=UserLocationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO))],
)
def link_user_to_location(
    location_id: str,
    user_id: str,
    session: Session = Depends(get_db),
) -> UserLocationModel:
    if session.get(LocationModel, location_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Local não encontrado")
    if session.get(UserModel, user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")

    link = session.get(UserLocationModel, (user_id, location_id))
    if link is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Usuário já vinculado ao local")

    link = UserLocationModel(user_id=user_id, location_id=location_id)
    session.add(link)
    session.commit()
    return link
