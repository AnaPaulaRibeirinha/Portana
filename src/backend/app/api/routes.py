from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.dependencies import get_access_service, require_roles
from app.application.access_service import AccessService
from app.application.ports import AccessAttempt
from app.config import get_settings
from app.domain.access import AccessDirection, UserRole

router = APIRouter(prefix=get_settings().api_v1_prefix, tags=["health"])


class AccessSimulationRequest(BaseModel):
    user_id: str = Field(min_length=1)
    access_point: str = Field(min_length=1)
    direction: AccessDirection = AccessDirection.BIDIRECTIONAL
    occurred_at: datetime | None = None
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)


class AccessAuthorizationRequest(BaseModel):
    credential_id: str = Field(min_length=1)
    access_point: str = Field(min_length=1)
    direction: AccessDirection = AccessDirection.BIDIRECTIONAL
    occurred_at: datetime | None = None
    idempotency_key: str | None = Field(default=None, min_length=1, max_length=128)


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/access-attempts/simulate", status_code=201)
def simulate_access(
    request: AccessSimulationRequest,
    service: AccessService = Depends(get_access_service),
    _current_user=Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO)),
) -> dict[str, object]:
    attempt = service.simulate(
        user_id=request.user_id,
        access_point=request.access_point,
        at=request.occurred_at or datetime.now(timezone.utc),
        direction=request.direction,
        idempotency_key=request.idempotency_key,
    )
    return _attempt_response(attempt)


@router.post("/access-attempts/authorize", status_code=201)
def authorize_access_attempt(
    request: AccessAuthorizationRequest,
    service: AccessService = Depends(get_access_service),
    _current_user=Depends(require_roles(UserRole.ADMIN, UserRole.PORTEIRO)),
) -> dict[str, object]:
    """Recebe uma leitura e deixa o Python controlar a decisão da passagem."""

    attempt = service.authorize_credential(
        credential_id=request.credential_id,
        access_point=request.access_point,
        at=request.occurred_at or datetime.now(timezone.utc),
        direction=request.direction,
        idempotency_key=request.idempotency_key,
    )
    return _attempt_response(attempt)


def _attempt_response(attempt: AccessAttempt) -> dict[str, object]:
    return {
        "id": attempt.id,
        "user_id": attempt.user_id,
        "user_name": attempt.user_name,
        "access_point": attempt.access_point,
        "decision": attempt.decision.value,
        "authorized_access": attempt.authorized_access,
        "denial_reason": attempt.denial_reason.value,
        "origin": attempt.origin,
        "direction": attempt.direction.value,
        "occurred_at": attempt.occurred_at.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z"),
    }
