from datetime import datetime, timezone
from functools import lru_cache
from hmac import compare_digest

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.infrastructure.database import get_db
from app.infrastructure.models import LocationModel, UserModel
from app.infrastructure.repositories import SqlAlchemyUserRepository
from app.infrastructure.security import verify_password

settings = get_settings()
router = APIRouter(prefix=settings.controller_api_prefix, tags=["controller"])
controller_bearer = HTTPBearer(auto_error=False)


class ControllerTokenRequest(BaseModel):
    """Credentials used by a device or integrator to obtain the controller token."""

    login: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


def controller_response(
    *,
    message: str,
    data: object = None,
    status_code: int = status.HTTP_200_OK,
) -> dict[str, object]:
    """Builds the response envelope used by the real Garen controller."""

    return {
        "success": 200 <= status_code < 300,
        "status_code": status_code,
        "message": message,
        "data": data,
        "debug": None,
    }


def require_controller_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(controller_bearer),
) -> None:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )
    if not compare_digest(credentials.credentials, settings.controller_api_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )


@router.post("/auth/token", response_model=None)
def controller_token(
    request: ControllerTokenRequest,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    """Exchange a Portana user login for the controller API token."""

    user = SqlAlchemyUserRepository(session).get_by_email(request.login.strip())
    if user is None or not user.active or not verify_password(request.password, user.password_hash):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content=controller_response(
                message="Invalid login or password.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            ),
            headers={"WWW-Authenticate": "Bearer"},
        )

    return controller_response(
        message="Token generated successfully.",
        data={"token": settings.controller_api_token},
    )
@router.get("/system/ping", dependencies=[Depends(require_controller_token)])
def system_ping() -> dict[str, object]:
    return controller_response(
        message="Pong.",
        data={
            "version": settings.controller_version,
            "clock": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        },
    )


@router.get("/system/version", dependencies=[Depends(require_controller_token)])
def system_version() -> dict[str, object]:
    return controller_response(
        message="System version retrieved successfully.",
        data={"version": settings.controller_version},
    )


@router.get("/system/check-data", dependencies=[Depends(require_controller_token)])
def system_check_data(session: Session = Depends(get_db)) -> dict[str, object]:
    has_users = session.scalar(select(UserModel.id).limit(1)) is not None
    has_locations = session.scalar(select(LocationModel.id).limit(1)) is not None
    has_data = has_users or has_locations
    message = (
        "The controller has provisioning data."
        if has_data
        else "The controller has no provisioning data."
    )
    return controller_response(message=message, data=has_data)
