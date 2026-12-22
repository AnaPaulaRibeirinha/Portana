from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.config import get_settings
from app.domain.access import CredentialType, UserRole
from app.infrastructure.database import get_db
from app.infrastructure.models import CredentialModel, UserModel
from app.infrastructure.repositories import SqlAlchemyUserRepository
from app.infrastructure.security import hash_lookup_value, hash_password

router = APIRouter(
    prefix=f"{get_settings().api_v1_prefix}/credentials",
    tags=["credentials"],
)


class CredentialCreateRequest(BaseModel):
    user_id: str = Field(min_length=1)
    credential_type: CredentialType
    value: str = Field(min_length=1, max_length=255)
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    credits: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def validate_validity(self) -> "CredentialCreateRequest":
        if self.valid_from is not None and self.valid_to is not None and self.valid_from >= self.valid_to:
            raise ValueError("valid_from deve ser anterior a valid_to")
        return self


class CredentialResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    credential_type: CredentialType
    active: bool
    valid_from: datetime | None
    valid_to: datetime | None
    credits: int | None
    user_id: str | None
    user_name: str | None
    situation: str


def _credential_response(credential: CredentialModel, session: Session) -> CredentialResponse:
    user = session.get(UserModel, credential.user_id) if credential.user_id else None
    now = datetime.now(timezone.utc)
    if not credential.active:
        situation = "disabled"
    elif credential.valid_to is not None and _as_utc(credential.valid_to) < now:
        situation = "expired"
    elif credential.credits is not None and credential.credits <= 0:
        situation = "no_credits"
    else:
        situation = "active"
    return CredentialResponse(
        id=credential.id,
        credential_type=credential.credential_type,
        active=credential.active,
        valid_from=credential.valid_from,
        valid_to=credential.valid_to,
        credits=credential.credits,
        user_id=credential.user_id,
        user_name=user.name if user is not None else None,
        situation=situation,
    )


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


@router.post(
    "",
    response_model=CredentialResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO))],
)
def create_credential(
    request: CredentialCreateRequest,
    session: Session = Depends(get_db),
) -> CredentialResponse:
    if SqlAlchemyUserRepository(session).get_by_id(request.user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")

    credential = CredentialModel(
        id=str(uuid4()),
        credential_type=request.credential_type.value,
        value_hash=hash_password(request.value),
        lookup_hash=hash_lookup_value(request.value),
        value_salt="managed-by-password-hasher",
        active=True,
        valid_from=request.valid_from,
        valid_to=request.valid_to,
        credits=request.credits,
        user_id=request.user_id,
    )
    session.add(credential)
    session.commit()
    session.refresh(credential)
    return _credential_response(credential, session)


@router.get(
    "/{credential_id}",
    response_model=CredentialResponse,
    dependencies=[Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO))],
)
def get_credential(credential_id: str, session: Session = Depends(get_db)) -> CredentialResponse:
    credential = session.get(CredentialModel, credential_id)
    if credential is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credencial não encontrada")
    return _credential_response(credential, session)
