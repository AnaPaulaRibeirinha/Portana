from fastapi import APIRouter, Depends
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

router = APIRouter(
    prefix=f"{get_settings().controller_api_prefix}/provisioning",
    tags=["provisioning"],
    dependencies=[Depends(require_controller_token)],
)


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
