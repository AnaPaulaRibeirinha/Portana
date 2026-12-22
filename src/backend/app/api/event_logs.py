from datetime import timezone

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.controller import controller_response, require_controller_token
from app.config import get_settings
from app.domain.access import AccessDecision
from app.infrastructure.database import get_db
from app.infrastructure.models import AccessAttemptModel, PortModel, UserModel

router = APIRouter(
    prefix=f"{get_settings().controller_api_prefix}/event-logs",
    tags=["event logs"],
    dependencies=[Depends(require_controller_token)],
)

_DENIAL_REASON_CODES = {
    AccessDecision.ALLOWED: 0,
    AccessDecision.CREDENTIAL_NOT_REGISTERED: 1,
    AccessDecision.CREDENTIAL_EXPIRED: 2,
    AccessDecision.CREDENTIAL_NO_CREDITS: 6,
    AccessDecision.USER_INACTIVE: 5,
    AccessDecision.USER_WITHOUT_LOCAL: 4,
    AccessDecision.MAX_CAPACITY: 7,
    AccessDecision.ANTI_PASSBACK: 10,
    AccessDecision.NO_ACTIVE_VISIT: 17,
    AccessDecision.LOCAL_OUTSIDE_VISIT: 18,
    AccessDecision.OUTSIDE_SCHEDULE: 8,
    AccessDecision.ACCESS_POINT_NOT_ALLOWED: 23,
    AccessDecision.FAKE_PLATE: 20,
    AccessDecision.DEVICE_WITHOUT_PORT: 16,
}


def _event_payload(attempt: AccessAttemptModel, session: Session) -> dict[str, object]:
    user = session.get(UserModel, attempt.user_id) if attempt.user_id != "unknown" else None
    port = session.get(PortModel, attempt.access_point)
    decision = AccessDecision(attempt.decision)
    authorized = decision is AccessDecision.ALLOWED
    location = port.location if port is not None else None

    return {
        "id": str(attempt.id),
        "timestamp": attempt.occurred_at.replace(tzinfo=timezone.utc).isoformat().replace("+00:00", "Z"),
        "user_id": user.id if user is not None else None,
        "user_name": attempt.user_name or (user.name if user is not None else None),
        "user_type": user.role if user is not None else None,
        "user_photo_url": None,
        "vehicle_id": None,
        "vehicle_license_plate": None,
        "vehicle_name": None,
        "local_id": location.id if location is not None else None,
        "local_name": location.name if location is not None else None,
        "unit_id": None,
        "unit_title": None,
        "port_id": port.id if port is not None else attempt.access_point,
        "port_name": port.name if port is not None else None,
        "direction": attempt.direction,
        "event_type": "ACCESS",
        "event_type_value": 0,
        "authorized_access": authorized,
        "denial_reason_value": _DENIAL_REASON_CODES[decision],
        "message": "Access authorized" if authorized else attempt.denial_reason,
        "command": None,
        "credential_id": None,
        "origin": attempt.origin,
    }


@router.get("/")
def list_event_logs(
    limit: int = Query(default=100, ge=0, le=1000),
    skip: int = Query(default=0, ge=0),
    session: Session = Depends(get_db),
) -> dict[str, object]:
    statement = (
        select(AccessAttemptModel)
        .order_by(desc(AccessAttemptModel.occurred_at), desc(AccessAttemptModel.id))
        .offset(skip)
    )
    if limit > 0:
        statement = statement.limit(limit)
    attempts = session.scalars(statement).all()
    events = [_event_payload(attempt, session) for attempt in attempts]
    return controller_response(
        message="Event records listed successfully.",
        data=events,
    )


@router.get("/{event_id}", response_model=None)
def get_event_log(event_id: int, session: Session = Depends(get_db)) -> dict[str, object] | JSONResponse:
    attempt = session.get(AccessAttemptModel, event_id)
    if attempt is None:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=controller_response(
                message=f"Event record with id '{event_id}' was not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            ),
        )
    return controller_response(
        message="Event record retrieved successfully.",
        data=_event_payload(attempt, session),
    )
