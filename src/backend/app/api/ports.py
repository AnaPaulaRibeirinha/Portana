from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.config import get_settings
from app.domain.access import UserRole
from app.infrastructure.database import get_db
from app.infrastructure.models import PortModel

router = APIRouter(prefix=f"{get_settings().api_v1_prefix}/ports", tags=["ports"])


class ActivePortResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    direction: str
    location_id: str | None
    network_address: str | None
    wiegand_number: int | None


@router.get(
    "/active",
    response_model=list[ActivePortResponse],
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO))],
)
def list_active_ports(
    query: str | None = Query(default=None, max_length=120),
    session: Session = Depends(get_db),
) -> list[PortModel]:
    statement = select(PortModel).where(PortModel.active.is_(True)).order_by(PortModel.name)
    if query and query.strip():
        pattern = f"%{query.strip()}%"
        statement = statement.where(PortModel.name.ilike(pattern))
    return list(session.scalars(statement))
