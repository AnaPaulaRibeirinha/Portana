from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.controller import controller_response, require_controller_token
from app.config import get_settings
from app.infrastructure.database import get_db
from app.infrastructure.models import CredentialModel

router = APIRouter(
    prefix=f"{get_settings().controller_api_prefix}/credentials",
    tags=["controller credentials"],
    dependencies=[Depends(require_controller_token)],
)


def _credential_payload(credential: CredentialModel) -> dict[str, object]:
    return {
        "id": credential.id,
        "user_id": credential.user_id,
        "guest_pass_id": None,
        "vehicle_id": None,
        "credential_type": credential.credential_type,
        "value": None,
        "valid_from": credential.valid_from.isoformat() if credential.valid_from else None,
        "valid_to": credential.valid_to.isoformat() if credential.valid_to else None,
        "credits": credential.credits,
        "is_enable": credential.active,
    }


def _not_found(credential_id: str) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=controller_response(
            message=f"Credential with id '{credential_id}' was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        ),
    )


@router.get("/")
def list_controller_credentials(session: Session = Depends(get_db)) -> dict[str, object]:
    credentials = session.scalars(select(CredentialModel).order_by(CredentialModel.id)).all()
    return controller_response(
        message="Credentials listed successfully.",
        data=[_credential_payload(credential) for credential in credentials],
    )


@router.get("/{credential_id}", response_model=None)
def get_controller_credential(
    credential_id: str,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    credential = session.get(CredentialModel, credential_id)
    if credential is None:
        return _not_found(credential_id)
    return controller_response(
        message="Credential retrieved successfully.",
        data=_credential_payload(credential),
    )


def _set_credential_status(
    credential_id: str,
    active: bool,
    session: Session,
) -> dict[str, object] | JSONResponse:
    credential = session.get(CredentialModel, credential_id)
    if credential is None:
        return _not_found(credential_id)
    credential.active = active
    session.commit()
    return controller_response(
        message=("Credential activated successfully." if active else "Credential deactivated successfully."),
        data=_credential_payload(credential),
    )


@router.put("/{credential_id}/activate", response_model=None)
def activate_controller_credential(
    credential_id: str,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    return _set_credential_status(credential_id, True, session)


@router.put("/{credential_id}/deactivate", response_model=None)
def deactivate_controller_credential(
    credential_id: str,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    return _set_credential_status(credential_id, False, session)
