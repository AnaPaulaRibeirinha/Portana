from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.domain.access import (
    AccessAuthorization,
    AccessDecision,
    AccessDirection,
    AccessSubject,
    DenialReason,
)


@dataclass(frozen=True)
class AccessAttempt:
    user_id: str
    access_point: str
    occurred_at: datetime
    decision: AccessDecision
    denial_reason: DenialReason = DenialReason.NONE

    @property
    def authorized_access(self) -> bool:
        return self.decision is AccessDecision.ALLOWED


class SubjectRepository(Protocol):
    def get_subject(self, user_id: str) -> AccessSubject | None: ...


class AuthorizationContextRepository(Protocol):
    def get_authorization(
        self,
        credential_id: str,
        access_point: str,
        at: datetime,
        direction: AccessDirection,
    ) -> AccessAuthorization | None: ...

    def record_access_state(
        self,
        local_id: str,
        subject_id: str,
        credential_id: str,
        direction: AccessDirection,
        occurred_at: datetime,
    ) -> None: ...

    def open_access_point(self, access_point: str, occurred_at: datetime) -> None: ...

    def get_authorization_by_value(
        self,
        value: str,
        credential_type: str,
        access_point: str,
        at: datetime,
        direction: AccessDirection,
    ) -> AccessAuthorization | None: ...


class AccessAttemptRepository(Protocol):
    def save(self, attempt: AccessAttempt) -> AccessAttempt: ...


class AccessEventPublisher(Protocol):
    def publish(self, attempt: AccessAttempt) -> None: ...


class NotificationSender(Protocol):
    def send_access_alert(self, attempt: AccessAttempt) -> None: ...
