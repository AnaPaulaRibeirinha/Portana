from datetime import datetime

from app.application.ports import (
    AccessAttempt,
    AccessAttemptRepository,
    AccessEventPublisher,
    NotificationSender,
    AuthorizationContextRepository,
    SubjectRepository,
)
from app.domain.access import (
    AccessAuthorization,
    AccessDecision,
    AccessDirection,
    authorize_access,
    denial_reason_for,
    decide_access,
)


class AccessService:
    def __init__(
        self,
        subjects: SubjectRepository,
        attempts: AccessAttemptRepository,
        events: AccessEventPublisher,
        notifications: NotificationSender,
        authorizations: AuthorizationContextRepository | None = None,
    ) -> None:
        self._subjects = subjects
        self._attempts = attempts
        self._events = events
        self._notifications = notifications
        self._authorizations = authorizations

    def simulate(self, user_id: str, access_point: str, at: datetime) -> AccessAttempt:
        subject = self._subjects.get_subject(user_id)
        decision = (
            AccessDecision.USER_INACTIVE
            if subject is None
            else decide_access(subject, access_point, at)
        )
        return self._record(user_id, access_point, at, decision)

    def authorize(self, request: AccessAuthorization) -> AccessAttempt:
        """Autoriza uma leitura já enriquecida com o contexto da controladora."""

        decision = authorize_access(request)
        if decision is AccessDecision.ALLOWED and self._authorizations is not None:
            record_access_state = getattr(self._authorizations, "record_access_state", None)
            if record_access_state is not None:
                record_access_state(
                    local_id=request.location.location_id,
                    subject_id=request.subject.user_id if request.subject is not None else "unknown",
                    credential_id=request.credential.credential_id,
                    direction=request.direction,
                    occurred_at=request.at,
                )
            open_access_point = getattr(self._authorizations, "open_access_point", None)
            if open_access_point is not None:
                open_access_point(request.access_point, request.at)
        user_id = request.subject.user_id if request.subject is not None else "unknown"
        return self._record(user_id, request.access_point, request.at, decision)

    def authorize_credential(
        self,
        credential_id: str,
        access_point: str,
        at: datetime,
        direction: AccessDirection,
    ) -> AccessAttempt:
        if self._authorizations is None:
            return self._record(
                "unknown",
                access_point,
                at,
                AccessDecision.CREDENTIAL_NOT_REGISTERED,
            )
        request = self._authorizations.get_authorization(credential_id, access_point, at, direction)
        if request is None:
            return self._record(
                "unknown",
                access_point,
                at,
                AccessDecision.CREDENTIAL_NOT_REGISTERED,
            )
        return self.authorize(request)

    def authorize_credential_value(
        self,
        value: str,
        credential_type: str,
        access_point: str,
        at: datetime,
        direction: AccessDirection,
    ) -> AccessAttempt:
        if self._authorizations is None:
            return self._record("unknown", access_point, at, AccessDecision.CREDENTIAL_NOT_REGISTERED)
        request = self._authorizations.get_authorization_by_value(
            value, credential_type, access_point, at, direction
        )
        if request is None:
            return self._record("unknown", access_point, at, AccessDecision.CREDENTIAL_NOT_REGISTERED)
        return self.authorize(request)

    def record_decision(
        self,
        user_id: str,
        access_point: str,
        at: datetime,
        decision: AccessDecision,
    ) -> AccessAttempt:
        return self._record(user_id, access_point, at, decision)

    def _record(self, user_id: str, access_point: str, at: datetime, decision: AccessDecision) -> AccessAttempt:
        attempt = AccessAttempt(user_id, access_point, at, decision, denial_reason_for(decision))
        saved = self._attempts.save(attempt)
        self._events.publish(saved)
        if saved.decision is not AccessDecision.ALLOWED:
            self._notifications.send_access_alert(saved)
        return saved
