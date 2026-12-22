from dataclasses import dataclass
from datetime import datetime, time
from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    PORTEIRO = "porteiro"
    MORADOR = "morador"
    VISITANTE = "visitante"


class CredentialType(StrEnum):
    CARD = "card"
    QR_CODE = "qr_code"
    PIN = "pin"
    TAG = "tag"
    FACIAL = "facial"
    LPR = "lpr"


class AccessDecision(StrEnum):
    ALLOWED = "allowed"
    CREDENTIAL_NOT_REGISTERED = "credential_not_registered"
    CREDENTIAL_EXPIRED = "credential_expired"
    CREDENTIAL_NO_CREDITS = "credential_no_credits"
    USER_INACTIVE = "user_inactive"
    USER_WITHOUT_LOCAL = "user_without_local"
    MAX_CAPACITY = "max_capacity"
    ANTI_PASSBACK = "anti_passback"
    NO_ACTIVE_VISIT = "no_active_visit"
    LOCAL_OUTSIDE_VISIT = "local_outside_visit"
    OUTSIDE_SCHEDULE = "outside_schedule"
    ACCESS_POINT_NOT_ALLOWED = "access_point_not_allowed"
    FAKE_PLATE = "fake_plate"
    DEVICE_WITHOUT_PORT = "device_without_port"


class DenialReason(StrEnum):
    """Motivo estável da recusa, espelhando o evento da controladora."""

    NONE = "none"
    CREDENTIAL_NOT_REGISTERED = "credential_not_registered"
    CREDENTIAL_EXPIRED = "credential_expired"
    CREDENTIAL_NO_CREDITS = "credential_no_credits"
    USER_INACTIVE = "user_inactive"
    USER_WITHOUT_LOCAL = "user_without_local"
    MAX_CAPACITY = "max_capacity"
    ANTI_PASSBACK = "anti_passback"
    NO_ACTIVE_VISIT = "no_active_visit"
    LOCAL_OUTSIDE_VISIT = "local_outside_visit"
    ACCESS_POINT_NOT_ALLOWED = "access_point_not_allowed"
    OUTSIDE_SCHEDULE = "outside_schedule"
    FAKE_PLATE = "fake_plate"
    DEVICE_WITHOUT_PORT = "device_without_port"


class AccessDirection(StrEnum):
    ENTRANCE = "entrance"
    EXIT = "exit"
    BIDIRECTIONAL = "bidirectional"


@dataclass(frozen=True)
class AccessRule:
    weekdays: frozenset[int]
    start_time: time
    end_time: time
    access_points: frozenset[str]

    def allows(self, at: datetime, access_point: str) -> bool:
        if at.weekday() not in self.weekdays:
            return False
        if access_point not in self.access_points:
            return False
        return self.start_time <= at.time() <= self.end_time


@dataclass(frozen=True)
class AccessSubject:
    user_id: str
    active: bool
    rule: AccessRule | None
    is_visitor: bool = False


@dataclass(frozen=True)
class AccessCredential:
    """Credencial apresentada à controladora Python."""

    credential_id: str
    registered: bool = True
    active: bool = True
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    credits: int | None = None


@dataclass(frozen=True)
class AccessLocation:
    location_id: str
    max_capacity: int | None = None
    current_capacity: int = 0
    anti_passback_enabled: bool = False


@dataclass(frozen=True)
class AccessAuthorization:
    subject: AccessSubject | None
    credential: AccessCredential
    location: AccessLocation
    access_point: str
    at: datetime
    direction: AccessDirection = AccessDirection.BIDIRECTIONAL
    subject_location_ids: frozenset[str] = frozenset()
    visit_active: bool = False
    visit_location_ids: frozenset[str] = frozenset()
    last_direction: AccessDirection | None = None
    idempotency_key: str | None = None


def authorize_access(request: AccessAuthorization) -> AccessDecision:
    """Aplica a ordem de validação da controladora antes de acionar uma porta."""

    credential = request.credential
    if not credential.registered or not credential.active:
        return AccessDecision.CREDENTIAL_NOT_REGISTERED
    if (credential.valid_from is not None and request.at < credential.valid_from) or (
        credential.valid_to is not None and request.at > credential.valid_to
    ):
        return AccessDecision.CREDENTIAL_EXPIRED
    if credential.credits is not None and credential.credits <= 0:
        return AccessDecision.CREDENTIAL_NO_CREDITS

    subject = request.subject
    if subject is None or not subject.active:
        return AccessDecision.USER_INACTIVE
    if request.location.location_id not in request.subject_location_ids:
        return AccessDecision.USER_WITHOUT_LOCAL
    if request.visit_active and request.location.location_id not in request.visit_location_ids:
        return AccessDecision.LOCAL_OUTSIDE_VISIT
    if not request.visit_active and request.subject.is_visitor:
        return AccessDecision.NO_ACTIVE_VISIT
    if not request.subject.is_visitor:
        if request.subject.rule is None:
            return AccessDecision.OUTSIDE_SCHEDULE
        if not request.subject.rule.allows(request.at, request.access_point):
            if request.access_point not in request.subject.rule.access_points:
                return AccessDecision.ACCESS_POINT_NOT_ALLOWED
            return AccessDecision.OUTSIDE_SCHEDULE
    if (
        request.direction is AccessDirection.ENTRANCE
        and request.location.max_capacity is not None
        and request.location.current_capacity >= request.location.max_capacity
    ):
        return AccessDecision.MAX_CAPACITY
    if (
        request.location.anti_passback_enabled
        and request.last_direction is not None
        and request.direction is not AccessDirection.BIDIRECTIONAL
        and request.last_direction is request.direction
    ):
        return AccessDecision.ANTI_PASSBACK
    return AccessDecision.ALLOWED


def decide_access(subject: AccessSubject, access_point: str, at: datetime) -> AccessDecision:
    if not subject.active:
        return AccessDecision.USER_INACTIVE
    if subject.rule is None:
        return AccessDecision.OUTSIDE_SCHEDULE
    if subject.rule.allows(at, access_point):
        return AccessDecision.ALLOWED
    if access_point not in subject.rule.access_points:
        return AccessDecision.ACCESS_POINT_NOT_ALLOWED
    return AccessDecision.OUTSIDE_SCHEDULE


def denial_reason_for(decision: AccessDecision) -> DenialReason:
    """Converte a decisão interna no motivo exposto pelo evento de acesso."""

    return {
        AccessDecision.ALLOWED: DenialReason.NONE,
        AccessDecision.CREDENTIAL_NOT_REGISTERED: DenialReason.CREDENTIAL_NOT_REGISTERED,
        AccessDecision.CREDENTIAL_EXPIRED: DenialReason.CREDENTIAL_EXPIRED,
        AccessDecision.CREDENTIAL_NO_CREDITS: DenialReason.CREDENTIAL_NO_CREDITS,
        AccessDecision.USER_INACTIVE: DenialReason.USER_INACTIVE,
        AccessDecision.USER_WITHOUT_LOCAL: DenialReason.USER_WITHOUT_LOCAL,
        AccessDecision.MAX_CAPACITY: DenialReason.MAX_CAPACITY,
        AccessDecision.ANTI_PASSBACK: DenialReason.ANTI_PASSBACK,
        AccessDecision.NO_ACTIVE_VISIT: DenialReason.NO_ACTIVE_VISIT,
        AccessDecision.LOCAL_OUTSIDE_VISIT: DenialReason.LOCAL_OUTSIDE_VISIT,
        AccessDecision.ACCESS_POINT_NOT_ALLOWED: DenialReason.ACCESS_POINT_NOT_ALLOWED,
        AccessDecision.OUTSIDE_SCHEDULE: DenialReason.OUTSIDE_SCHEDULE,
        AccessDecision.FAKE_PLATE: DenialReason.FAKE_PLATE,
        AccessDecision.DEVICE_WITHOUT_PORT: DenialReason.DEVICE_WITHOUT_PORT,
    }[decision]
