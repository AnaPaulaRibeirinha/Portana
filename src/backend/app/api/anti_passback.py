from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.controller import controller_response, require_controller_token
from app.config import get_settings
from app.infrastructure.database import get_db
from app.infrastructure.models import (
    AntiPassbackStateModel,
    CredentialModel,
    LocationModel,
    UserModel,
)

router = APIRouter(
    prefix=get_settings().controller_api_prefix,
    tags=["anti-passback"],
    dependencies=[Depends(require_controller_token)],
)


class AntiPassbackStateRequest(BaseModel):
    local_id: str = Field(min_length=1)
    subject_type: Literal["user", "vehicle", "credential"]
    subject_id: str = Field(min_length=1)
    state: Literal["Inside", "Outside"] | None
    occurred_at: datetime


def _result(applied: bool, reason: str) -> dict[str, object]:
    return controller_response(
        message="Anti-passback state processed.",
        data={"applied": applied, "reason": reason},
    )


@router.put("/anti-passback/state")
def set_anti_passback_state(
    request: AntiPassbackStateRequest,
    session: Session = Depends(get_db),
) -> dict[str, object]:
    location = session.get(LocationModel, request.local_id)
    if location is None:
        return _result(False, "local_unknown")
    if not location.anti_passback_enabled:
        return _result(False, "anti_passback_off")

    if request.subject_type == "user" and session.get(UserModel, request.subject_id) is None:
        return _result(False, "subject_unknown")
    if request.subject_type == "credential" and session.get(CredentialModel, request.subject_id) is None:
        return _result(False, "subject_unknown")
    if request.subject_type == "vehicle":
        return _result(False, "subject_unknown")

    latest = session.scalar(
        select(AntiPassbackStateModel)
        .where(
            AntiPassbackStateModel.local_id == request.local_id,
            AntiPassbackStateModel.subject_type == request.subject_type,
            AntiPassbackStateModel.subject_id == request.subject_id,
        )
        .order_by(desc(AntiPassbackStateModel.occurred_at), desc(AntiPassbackStateModel.id))
        .limit(1)
    )
    if latest is not None and request.occurred_at <= latest.occurred_at:
        return _result(False, "older")

    session.add(
        AntiPassbackStateModel(
            local_id=request.local_id,
            subject_type=request.subject_type,
            subject_id=request.subject_id,
            state=request.state,
            occurred_at=request.occurred_at,
        )
    )
    session.commit()
    return _result(True, "applied")
