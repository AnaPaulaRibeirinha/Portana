from datetime import datetime

from app.application.ports import (
    AccessAttempt,
    AccessAttemptRepository,
    AccessEventPublisher,
    NotificationSender,
    SubjectRepository,
)
from app.domain.access import (
    AccessAuthorization,
    AccessDecision,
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
    ) -> None:
        self._subjects = subjects
        self._attempts = attempts
        self._events = events
        self._notifications = notifications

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
        user_id = request.subject.user_id if request.subject is not None else "unknown"
        return self._record(user_id, request.access_point, request.at, decision)

    def _record(self, user_id: str, access_point: str, at: datetime, decision: AccessDecision) -> AccessAttempt:
        attempt = AccessAttempt(user_id, access_point, at, decision, denial_reason_for(decision))
        saved = self._attempts.save(attempt)
        self._events.publish(saved)
        if saved.decision is not AccessDecision.ALLOWED:
            self._notifications.send_access_alert(saved)
        return saved
