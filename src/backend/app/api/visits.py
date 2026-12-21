from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.config import get_settings
from app.domain.access import UserRole
from app.infrastructure.database import get_db
from app.infrastructure.models import LocationModel, UserModel, VisitLocationModel, VisitModel

router = APIRouter(
    prefix=f"{get_settings().api_v1_prefix}/visits",
    tags=["visits"],
)


class VisitCreateRequest(BaseModel):
    visitor_id: str = Field(min_length=1)
    valid_from: datetime
    valid_to: datetime
    location_ids: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_visit(self) -> "VisitCreateRequest":
        if self.valid_from >= self.valid_to:
            raise ValueError("valid_from deve ser anterior a valid_to")
        if len(set(self.location_ids)) != len(self.location_ids):
            raise ValueError("location_ids não pode conter locais repetidos")
        return self


class VisitResponse(BaseModel):
    id: str
    visitor_id: str
    valid_from: datetime
    valid_to: datetime
    active: bool
    location_ids: list[str]


def _to_response(visit: VisitModel) -> VisitResponse:
    return VisitResponse(
        id=visit.id,
        visitor_id=visit.visitor_id,
        valid_from=visit.valid_from,
        valid_to=visit.valid_to,
        active=visit.active,
        location_ids=[link.location_id for link in visit.locations],
    )


@router.post(
    "",
    response_model=VisitResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO, UserRole.MORADOR))],
)
def create_visit(
    request: VisitCreateRequest,
    session: Session = Depends(get_db),
) -> VisitResponse:
    visitor = session.get(UserModel, request.visitor_id)
    if visitor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Visitante não encontrado")
    if visitor.role != UserRole.VISITANTE.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A visita deve estar vinculada a um usuário visitante",
        )

    locations = list(
        session.scalars(select(LocationModel).where(LocationModel.id.in_(request.location_ids))).all()
    )
    found_location_ids = {location.id for location in locations}
    missing_location_ids = set(request.location_ids) - found_location_ids
    if missing_location_ids:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Locais não encontrados: {sorted(missing_location_ids)}",
        )

    visit = VisitModel(
        id=str(uuid4()),
        visitor_id=visitor.id,
        valid_from=request.valid_from,
        valid_to=request.valid_to,
        active=True,
    )
    visit.locations = [VisitLocationModel(location_id=location.id) for location in locations]
    session.add(visit)
    session.commit()
    session.refresh(visit)
    return _to_response(visit)


@router.get(
    "/{visit_id}",
    response_model=VisitResponse,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO, UserRole.MORADOR))],
)
def get_visit(visit_id: str, session: Session = Depends(get_db)) -> VisitResponse:
    visit = session.get(VisitModel, visit_id)
    if visit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Visita não encontrada")
    return _to_response(visit)


@router.post(
    "/{visit_id}/deactivate",
    response_model=VisitResponse,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO, UserRole.MORADOR))],
)
def deactivate_visit(visit_id: str, session: Session = Depends(get_db)) -> VisitResponse:
    visit = session.get(VisitModel, visit_id)
    if visit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Visita não encontrada")
    visit.active = False
    session.commit()
    session.refresh(visit)
    return _to_response(visit)
