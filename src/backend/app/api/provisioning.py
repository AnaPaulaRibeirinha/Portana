from datetime import datetime
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.controller import controller_response, require_controller_token
from app.config import get_settings
from app.infrastructure.database import get_db
from app.infrastructure.models import (
    CredentialModel,
    LocationModel,
    PortModel,
    UserLocationModel,
    UserModel,
    VisitLocationModel,
    VisitModel,
)
from app.infrastructure.security import hash_lookup_value, hash_password

router = APIRouter(
    prefix=f"{get_settings().controller_api_prefix}/provisioning",
    tags=["provisioning"],
    dependencies=[Depends(require_controller_token)],
)


class BulkProvisioningRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    board_id: str | None = None
    Locals: list[dict[str, Any]] = Field(default_factory=list)
    Users: list[dict[str, Any]] = Field(default_factory=list)
    Ports: list[dict[str, Any]] = Field(default_factory=list)
    Credentials: list[dict[str, Any]] = Field(default_factory=list)
    UserLocals: list[dict[str, Any]] = Field(default_factory=list)
    Visits: list[dict[str, Any]] = Field(default_factory=list)
    VisitLocals: list[dict[str, Any]] = Field(default_factory=list)


_SUPPORTED_COLLECTIONS = {
    "Locals",
    "Users",
    "Ports",
    "Credentials",
    "UserLocals",
    "Visits",
    "VisitLocals",
}


def _error(message: str, status_code: int = status.HTTP_400_BAD_REQUEST) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=controller_response(message=message, status_code=status_code),
    )


def _value(item: dict[str, Any], name: str, fallback: Any = None) -> Any:
    return item[name] if name in item else fallback


def _normalize_role(value: Any) -> str:
    return {
        "resident": "morador",
        "morador": "morador",
        "visitor": "visitante",
        "visitante": "visitante",
        "porter": "porteiro",
        "porteiro": "porteiro",
        "admin": "admin",
    }.get(str(value).lower(), str(value).lower())


def _normalize_direction(value: Any) -> str:
    return {
        "entrance": "entrance",
        "entrada": "entrance",
        "exit": "exit",
        "saida": "exit",
        "both": "bidirectional",
        "bidirectional": "bidirectional",
    }.get(str(value).lower(), str(value).lower())


def _normalize_credential_type(value: Any) -> str:
    return {
        "qrcode": "qr_code",
        "qr_code": "qr_code",
        "lpr": "lpr",
        "facial": "facial",
        "card": "card",
        "tag": "tag",
        "pin": "pin",
    }.get(str(value).lower(), str(value).lower())


def _parse_datetime(value: Any, field_name: str) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str) and value.strip():
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError(f"{field_name} must be a valid ISO-8601 datetime.") from error
    raise ValueError(f"{field_name} is required.")


def _validate_bulk_request(request: BulkProvisioningRequest, session: Session) -> str | None:
    collections = request.model_dump(exclude={"board_id"})
    unsupported = sorted(
        name for name, value in collections.items() if name not in _SUPPORTED_COLLECTIONS and value
    )
    if unsupported:
        return f"Unsupported provisioning collections: {', '.join(unsupported)}."

    for collection_name in _SUPPORTED_COLLECTIONS - {"UserLocals", "VisitLocals"}:
        records = getattr(request, collection_name)
        ids = [_value(record, "Id") for record in records]
        if any(not record_id for record_id in ids):
            return f"{collection_name} records require an Id."
        if len(ids) != len(set(ids)):
            return f"{collection_name} contains duplicated Id values."

    user_local_keys = [
        (_value(record, "UserId"), _value(record, "LocalId")) for record in request.UserLocals
    ]
    if any(not user_id or not local_id for user_id, local_id in user_local_keys):
        return "UserLocals records require UserId and LocalId."
    if len(user_local_keys) != len(set(user_local_keys)):
        return "UserLocals contains duplicated UserId and LocalId values."

    visit_ids = [_value(record, "Id") for record in request.Visits]
    if any(not visit_id for visit_id in visit_ids):
        return "Visits records require an Id."
    if len(visit_ids) != len(set(visit_ids)):
        return "Visits contains duplicated Id values."

    visit_local_keys = [
        (_value(record, "VisitId"), _value(record, "LocalId")) for record in request.VisitLocals
    ]
    if any(not visit_id or not local_id for visit_id, local_id in visit_local_keys):
        return "VisitLocals records require VisitId and LocalId."
    if len(visit_local_keys) != len(set(visit_local_keys)):
        return "VisitLocals contains duplicated VisitId and LocalId values."

    local_ids = {record["Id"] for record in request.Locals}
    user_ids = {record["Id"] for record in request.Users}
    known_local_ids = local_ids | {row.id for row in session.scalars(select(LocationModel)).all()}
    known_user_ids = user_ids | {row.id for row in session.scalars(select(UserModel)).all()}
    known_visit_ids = {record["Id"] for record in request.Visits} | {
        row.id for row in session.scalars(select(VisitModel)).all()
    }

    for record in request.Ports:
        local_id = _value(record, "LocalId")
        if local_id and local_id not in known_local_ids:
            return f"Ports references unknown LocalId '{local_id}'."
        open_time = _value(record, "OpenTime", 5)
        if not isinstance(open_time, int) or isinstance(open_time, bool) or open_time <= 0:
            return "Ports OpenTime must be greater than zero."

    for record in request.Credentials:
        user_id = _value(record, "UserId")
        if user_id and user_id not in known_user_ids:
            return f"Credentials references unknown UserId '{user_id}'."
        if not _value(record, "CredentialType"):
            return "Credentials records require CredentialType."

    for record in request.UserLocals:
        if _value(record, "UserId") not in known_user_ids:
            return f"UserLocals references unknown UserId '{_value(record, 'UserId')}'."
        if _value(record, "LocalId") not in known_local_ids:
            return f"UserLocals references unknown LocalId '{_value(record, 'LocalId')}'."

    for record in request.Visits:
        visitor_id = _value(record, "VisitorId")
        if visitor_id not in known_user_ids:
            return f"Visits references unknown VisitorId '{visitor_id}'."
        try:
            valid_from = _parse_datetime(_value(record, "ValidFrom"), "Visits.ValidFrom")
            valid_to = _parse_datetime(_value(record, "ValidTo"), "Visits.ValidTo")
        except ValueError as error:
            return str(error)
        if valid_from >= valid_to:
            return "Visits ValidFrom must be earlier than ValidTo."

    for record in request.VisitLocals:
        if _value(record, "VisitId") not in known_visit_ids:
            return f"VisitLocals references unknown VisitId '{_value(record, 'VisitId')}'."
        if _value(record, "LocalId") not in known_local_ids:
            return f"VisitLocals references unknown LocalId '{_value(record, 'LocalId')}'."
    return None


def _upsert_bulk(request: BulkProvisioningRequest, session: Session) -> int:
    processed = 0
    for record in request.Locals:
        location = session.get(LocationModel, record["Id"])
        if location is None:
            location = LocationModel(id=record["Id"], name=str(_value(record, "Name", record["Id"])))
            session.add(location)
        location.name = str(_value(record, "Name", location.name))
        location.max_capacity = _value(record, "MaxCapacity")
        location.current_capacity = _value(record, "CurrentCapacity", location.current_capacity)
        location.anti_passback_enabled = bool(_value(record, "AntiPassBackEnabled", False))
        location.anti_passback_reset_time = _value(record, "AntiPassBackResetTime")
        processed += 1

    for record in request.Users:
        user = session.get(UserModel, record["Id"])
        if user is None:
            user = UserModel(
                id=record["Id"],
                name=str(_value(record, "Name", record["Id"])),
                email=str(_value(record, "Email", f"{record['Id']}@provisioned.local")).lower(),
                password_hash=hash_password(str(uuid4())),
                role=_normalize_role(_value(record, "UserType", "morador")),
            )
            session.add(user)
        user.name = str(_value(record, "Name", user.name))
        user.email = str(_value(record, "Email", user.email)).lower()
        user.role = _normalize_role(_value(record, "UserType", user.role))
        user.active = bool(_value(record, "IsEnable", True))
        processed += 1

    for record in request.Ports:
        port = session.get(PortModel, record["Id"])
        if port is None:
            port = PortModel(
                id=record["Id"],
                name=str(_value(record, "Name", record["Id"])),
                direction=_normalize_direction(_value(record, "Direction", "bidirectional")),
            )
            session.add(port)
        port.name = str(_value(record, "Name", port.name))
        port.direction = _normalize_direction(_value(record, "Direction", port.direction))
        port.location_id = _value(record, "LocalId", port.location_id)
        port.open_time = _value(record, "OpenTime", port.open_time or 5)
        port.active = bool(_value(record, "IsEnable", True))
        port.network_address = _value(record, "NetworkAddress", port.network_address)
        port.wiegand_number = _value(record, "WiegandNumber", port.wiegand_number)
        processed += 1

    for record in request.Credentials:
        credential = session.get(CredentialModel, record["Id"])
        value = _value(record, "Value")
        if credential is None:
            if not value:
                raise ValueError(f"Credential '{record['Id']}' requires Value on first provisioning.")
            credential = CredentialModel(
                id=record["Id"],
                credential_type=_normalize_credential_type(record["CredentialType"]),
                value_hash=hash_password(str(value)),
                lookup_hash=hash_lookup_value(str(value)),
                value_salt="managed-by-password-hasher",
            )
            session.add(credential)
        if value:
            credential.value_hash = hash_password(str(value))
            credential.lookup_hash = hash_lookup_value(str(value))
        credential.credential_type = _normalize_credential_type(record["CredentialType"])
        credential.user_id = _value(record, "UserId", credential.user_id)
        credential.active = bool(_value(record, "IsEnable", True))
        credential.valid_from = _value(record, "ValidFrom", credential.valid_from)
        credential.valid_to = _value(record, "ValidTo", credential.valid_to)
        credential.credits = _value(record, "Credits", credential.credits)
        processed += 1

    for record in request.Visits:
        visit = session.get(VisitModel, record["Id"])
        is_new = visit is None
        valid_from = _parse_datetime(_value(record, "ValidFrom"), "Visits.ValidFrom")
        valid_to = _parse_datetime(_value(record, "ValidTo"), "Visits.ValidTo")
        if is_new:
            visit = VisitModel(
                id=record["Id"],
                visitor_id=record["VisitorId"],
                valid_from=valid_from,
                valid_to=valid_to,
            )
            session.add(visit)
        else:
            visit.visitor_id = record["VisitorId"]
            visit.valid_from = valid_from
            visit.valid_to = valid_to
        visit.active = bool(_value(record, "IsEnable", True if is_new else visit.active))
        processed += 1

    for record in request.UserLocals:
        key = (_value(record, "UserId"), _value(record, "LocalId"))
        if session.get(UserLocationModel, key) is None:
            session.add(UserLocationModel(user_id=key[0], location_id=key[1]))
            processed += 1

    for record in request.VisitLocals:
        key = (_value(record, "VisitId"), _value(record, "LocalId"))
        if session.get(VisitLocationModel, key) is None:
            session.add(VisitLocationModel(visit_id=key[0], location_id=key[1]))
            processed += 1
    return processed


def _export_snapshot(session: Session) -> dict[str, object]:
    locations = session.scalars(select(LocationModel).order_by(LocationModel.id)).all()
    users = session.scalars(select(UserModel).order_by(UserModel.id)).all()
    ports = session.scalars(select(PortModel).order_by(PortModel.id)).all()
    credentials = session.scalars(select(CredentialModel).order_by(CredentialModel.id)).all()
    visits = session.scalars(select(VisitModel).order_by(VisitModel.id)).all()
    user_locations = session.scalars(select(UserLocationModel)).all()
    visit_locations = session.scalars(select(VisitLocationModel)).all()

    return {
        "Locals": [
            {
                "Id": location.id,
                "Name": location.name,
                "LocalType": "HumanZone",
                "MaxCapacity": location.max_capacity,
                "CurrentCapacity": location.current_capacity,
                "AntiPassBackEnabled": location.anti_passback_enabled,
                "AntiPassBackResetTime": location.anti_passback_reset_time,
            }
            for location in locations
        ],
        "Users": [
            {
                "Id": user.id,
                "UserType": user.role,
                "Name": user.name,
                "Email": user.email,
                "IsEnable": user.active,
            }
            for user in users
        ],
        "Ports": [
            {
                "Id": port.id,
                "PortType": "Board",
                "LocalId": port.location_id,
                "Name": port.name,
                "Direction": port.direction,
                "OpenTime": port.open_time,
                "IsEnable": port.active,
                "NetworkAddress": port.network_address,
                "WiegandNumber": port.wiegand_number,
            }
            for port in ports
        ],
        "Credentials": [
            {
                "Id": credential.id,
                "UserId": credential.user_id,
                "CredentialType": credential.credential_type,
                # Credential values are intentionally not recoverable from the
                # current one-way storage model.
                "Value": None,
                "ValidFrom": credential.valid_from.isoformat() if credential.valid_from else None,
                "ValidTo": credential.valid_to.isoformat() if credential.valid_to else None,
                "Credits": credential.credits,
                "IsEnable": credential.active,
            }
            for credential in credentials
        ],
        "Visits": [
            {
                "Id": visit.id,
                "VisitorId": visit.visitor_id,
                "ValidFrom": visit.valid_from.isoformat(),
                "ValidTo": visit.valid_to.isoformat(),
                "IsEnable": visit.active,
            }
            for visit in visits
        ],
        "UserLocals": [
            {"UserId": link.user_id, "LocalId": link.location_id} for link in user_locations
        ],
        "VisitLocals": [
            {"VisitId": link.visit_id, "LocalId": link.location_id} for link in visit_locations
        ],
        "Groups": [],
        "TimeSchedules": [],
        "VehicleBrands": [],
        "VehicleModels": [],
        "Units": [],
        "GuestPasses": [],
        "Vehicles": [],
        "GroupLocals": [],
        "GroupTimeSchedules": [],
        "UserGroups": [],
        "UserTimeSchedules": [],
        "LocalTimeSchedules": [],
        "UserUnits": [],
        "VisitHosts": [],
        "PortInteractors": [],
        "PGMRules": [],
    }


@router.get("/bulk")
def export_bulk_provisioning(session: Session = Depends(get_db)) -> dict[str, object]:
    return controller_response(
        message="Provisioning exported successfully.",
        data=_export_snapshot(session),
    )


@router.post("/bulk", response_model=None)
def apply_bulk_provisioning(
    request: BulkProvisioningRequest,
    session: Session = Depends(get_db),
) -> dict[str, object] | JSONResponse:
    validation_error = _validate_bulk_request(request, session)
    if validation_error is not None:
        return _error(validation_error)
    try:
        records_processed = _upsert_bulk(request, session)
        session.commit()
    except (ValueError, TypeError) as error:
        session.rollback()
        return _error(str(error))
    return controller_response(
        message=f"Provisioning completed successfully. {records_processed} records processed.",
        data={"records_processed": records_processed},
    )
