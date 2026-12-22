from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.config import get_settings
from app.domain.access import UserRole
from app.infrastructure.database import get_db
from app.infrastructure.models import AccessAttemptModel
from app.infrastructure.repositories import SqlAlchemyAccessAttemptRepository

router = APIRouter(
    prefix=f"{get_settings().api_v1_prefix}/access-attempts",
    tags=["access attempts"],
)


class AccessAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: str
    user_name: str | None
    access_point: str
    occurred_at: datetime
    decision: str
    authorized_access: bool
    denial_reason: str
    origin: str | None
    direction: str | None


@router.get(
    "",
    response_model=list[AccessAttemptResponse],
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO))],
)
def list_access_attempts(
    limit: int = Query(default=50, ge=1, le=100),
    session: Session = Depends(get_db),
) -> list[AccessAttemptModel]:
    return SqlAlchemyAccessAttemptRepository(session).list_recent(limit)
