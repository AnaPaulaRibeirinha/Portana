from dataclasses import replace
from datetime import datetime, timezone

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

    def simulate(
        self,
        user_id: str,
        access_point: str,
        at: datetime,
        direction: AccessDirection = AccessDirection.BIDIRECTIONAL,
        idempotency_key: str | None = None,
    ) -> AccessAttempt:
        at = _utc_naive(at)
        existing = self._find_existing(idempotency_key)
        if existing is not None:
            return existing
        subject = self._subjects.get_subject(user_id)
        decision = (
            AccessDecision.USER_INACTIVE
            if subject is None
            else decide_access(subject, access_point, at)
        )
        return self._record(
            user_id,
            access_point,
            at,
            decision,
            origin="simulation",
            direction=direction,
            idempotency_key=idempotency_key,
        )

    def authorize(self, request: AccessAuthorization) -> AccessAttempt:
        """Autoriza uma leitura já enriquecida com o contexto da controladora."""

        request = replace(request, at=_utc_naive(request.at))
        existing = self._find_existing(request.idempotency_key)
        if existing is not None:
            return existing
        decision = authorize_access(request)
        if decision is AccessDecision.ALLOWED and self._authorizations is not None:
            consume_credit = getattr(self._authorizations, "consume_credential_credit", None)
            if consume_credit is not None:
                consume_credit(request.credential.credential_id)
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
        return self._record(
            user_id,
            request.access_point,
            request.at,
            decision,
            origin="validation",
            direction=request.direction,
            idempotency_key=request.idempotency_key,
        )

    def authorize_credential(
        self,
        credential_id: str,
        access_point: str,
        at: datetime,
        direction: AccessDirection,
        idempotency_key: str | None = None,
    ) -> AccessAttempt:
        at = _utc_naive(at)
        existing = self._find_existing(idempotency_key)
        if existing is not None:
            return existing
        if self._authorizations is None:
            return self._record(
                "unknown",
                access_point,
                at,
                AccessDecision.CREDENTIAL_NOT_REGISTERED,
                origin="validation",
                direction=direction,
                idempotency_key=idempotency_key,
            )
        request = self._authorizations.get_authorization(credential_id, access_point, at, direction)
        if request is None:
            return self._record(
                "unknown",
                access_point,
                at,
                AccessDecision.CREDENTIAL_NOT_REGISTERED,
                origin="validation",
                direction=direction,
                idempotency_key=idempotency_key,
            )
        return self.authorize(replace(request, idempotency_key=idempotency_key))

    def authorize_credential_value(
        self,
        value: str,
        credential_type: str,
        access_point: str,
        at: datetime,
        direction: AccessDirection,
        idempotency_key: str | None = None,
    ) -> AccessAttempt:
        at = _utc_naive(at)
        existing = self._find_existing(idempotency_key)
        if existing is not None:
            return existing
        if self._authorizations is None:
            return self._record(
                "unknown",
                access_point,
                at,
                AccessDecision.CREDENTIAL_NOT_REGISTERED,
                origin="validation",
                direction=direction,
                idempotency_key=idempotency_key,
            )
        request = self._authorizations.get_authorization_by_value(
            value, credential_type, access_point, at, direction
        )
        if request is None:
            return self._record(
                "unknown",
                access_point,
                at,
                AccessDecision.CREDENTIAL_NOT_REGISTERED,
                origin="validation",
                direction=direction,
                idempotency_key=idempotency_key,
            )
        return self.authorize(replace(request, idempotency_key=idempotency_key))

    def record_decision(
        self,
        user_id: str,
        access_point: str,
        at: datetime,
        decision: AccessDecision,
    ) -> AccessAttempt:
        return self._record(
            user_id,
            access_point,
            _utc_naive(at),
            decision,
            origin="validation",
            direction=AccessDirection.BIDIRECTIONAL,
        )

    def _record(
        self,
        user_id: str,
        access_point: str,
        at: datetime,
        decision: AccessDecision,
        *,
        origin: str,
        direction: AccessDirection,
        idempotency_key: str | None = None,
    ) -> AccessAttempt:
        attempt = AccessAttempt(
            user_id,
            access_point,
            at,
            decision,
            denial_reason_for(decision),
            origin=origin,
            direction=direction,
            idempotency_key=idempotency_key,
        )
        saved = self._attempts.save(attempt)
        self._events.publish(saved)
        if saved.decision is not AccessDecision.ALLOWED:
            self._notifications.send_access_alert(saved)
        return saved

    def _find_existing(self, idempotency_key: str | None) -> AccessAttempt | None:
        if not idempotency_key:
            return None
        find_existing = getattr(self._attempts, "find_by_idempotency_key", None)
        return find_existing(idempotency_key) if find_existing is not None else None


def _utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)
