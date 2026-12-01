from datetime import time

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.config import get_settings
from app.domain.access import UserRole
from app.infrastructure.database import get_db
from app.infrastructure.models import AccessRuleModel, UserModel
from app.infrastructure.repositories import SqlAlchemyUserRepository

router = APIRouter(
    prefix=f"{get_settings().api_v1_prefix}/access-rules",
    tags=["access rules"],
)


class AccessRuleRequest(BaseModel):
    user_id: str = Field(min_length=1)
    weekdays: list[int] = Field(min_length=1, max_length=7)
    start_time: time
    end_time: time
    access_points: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_rule(self) -> "AccessRuleRequest":
        if any(day < 0 or day > 6 for day in self.weekdays):
            raise ValueError("weekdays deve conter valores entre 0 e 6")
        if len(set(self.weekdays)) != len(self.weekdays):
            raise ValueError("weekdays não pode conter dias repetidos")
        if self.start_time >= self.end_time:
            raise ValueError("start_time deve ser anterior a end_time")
        if any(not point.strip() for point in self.access_points):
            raise ValueError("access_points não pode conter valores vazios")
        return self


class AccessRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    weekdays: list[int]
    start_time: time
    end_time: time
    access_points: list[str]


@router.put(
    "/{user_id}",
    response_model=AccessRuleResponse,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO))],
)
def upsert_access_rule(
    user_id: str,
    request: AccessRuleRequest,
    session: Session = Depends(get_db),
) -> AccessRuleModel:
    if request.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id divergente")
    user = SqlAlchemyUserRepository(session).get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")

    rule = session.query(AccessRuleModel).filter_by(user_id=user_id).one_or_none()
    if rule is None:
        rule = AccessRuleModel(user_id=user_id)
        session.add(rule)
    rule.weekdays = request.weekdays
    rule.start_time = request.start_time
    rule.end_time = request.end_time
    rule.access_points = [point.strip() for point in request.access_points]
    session.commit()
    session.refresh(rule)
    return rule


@router.get(
    "/{user_id}",
    response_model=AccessRuleResponse,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO))],
)
def get_access_rule(user_id: str, session: Session = Depends(get_db)) -> AccessRuleModel:
    rule = session.query(AccessRuleModel).filter_by(user_id=user_id).one_or_none()
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Regra não encontrada")
    return rule
