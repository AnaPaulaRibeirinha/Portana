import re
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Request

from app.api.dependencies import get_access_service
from app.application.access_service import AccessService
from app.domain.access import AccessDecision, AccessDirection

router = APIRouter(prefix="/api", tags=["device callbacks"])


def normalize_plate(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", value).upper()


def extract_plate(payload: dict[str, Any]) -> tuple[str | None, bool | None]:
    alarm = payload.get("AlarmInfoPlate", payload)
    result = alarm.get("result", {}) if isinstance(alarm, dict) else {}
    plate_result = result.get("PlateResult", {}) if isinstance(result, dict) else {}
    plate = plate_result.get("license")
    if not isinstance(plate, str) or not normalize_plate(plate):
        return None, plate_result.get("realplate")
    return normalize_plate(plate), plate_result.get("realplate")


def lpr_response(granted: bool) -> dict[str, object]:
    return {
        "Response_AlarmInfoPlate": {
            "info": "ok" if granted else "no",
            "content": "retransfer_stop",
            "is_pay": "false",
            "serialData": [],
        }
    }


@router.post("/lpr")
def receive_lpr(
    payload: dict[str, Any],
    request: Request,
    service: AccessService = Depends(get_access_service),
) -> dict[str, object]:
    plate, real_plate = extract_plate(payload)
    if plate is None:
        return lpr_response(False)

    header_port = request.headers.get("X-Port-Id")
    client_host = request.client.host if request.client else None
    access_point = header_port or client_host or "unknown"
    occurred_at = datetime.now()
    if real_plate is False:
        service.record_decision("unknown", access_point, occurred_at, AccessDecision.FAKE_PLATE)
        return lpr_response(False)

    attempt = service.authorize_credential_value(
        value=plate,
        credential_type="lpr",
        access_point=access_point,
        at=occurred_at,
        direction=AccessDirection.ENTRANCE,
    )
    return lpr_response(attempt.authorized_access)
