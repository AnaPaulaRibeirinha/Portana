from dataclasses import replace
from datetime import datetime, timedelta

from sqlalchemy import desc, select
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.application.ports import (
    AccessAttempt,
    AccessAttemptRepository,
    AuthorizationContextRepository,
    SubjectRepository,
)
from app.domain.access import (
    AccessAuthorization,
    AccessCredential,
    AccessDecision,
    AccessDirection,
    DenialReason,
    AccessLocation,
    AccessRule,
    AccessSubject,
)
from app.infrastructure.models import (
    AntiPassbackStateModel,
    AccessAttemptModel,
    CredentialModel,
    PortModel,
    UserModel,
    VisitModel,
)
from app.infrastructure.security import hash_lookup_value


class SqlAlchemySubjectRepository(SubjectRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_subject(self, user_id: str) -> AccessSubject | None:
        user = self._session.scalar(select(UserModel).where(UserModel.id == user_id))
        if user is None:
            return None
        rule = user.access_rule
        domain_rule = None
        if rule is not None:
            domain_rule = AccessRule(
                weekdays=frozenset(rule.weekdays),
                start_time=rule.start_time,
                end_time=rule.end_time,
                access_points=frozenset(rule.access_points),
            )
        return AccessSubject(user_id=user.id, active=user.active, rule=domain_rule)


class SqlAlchemyAuthorizationContextRepository(AuthorizationContextRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_authorization(
        self,
        credential_id: str,
        access_point: str,
        at: datetime,
        direction: AccessDirection,
    ) -> AccessAuthorization | None:
        credential = self._session.scalar(
            select(CredentialModel).where(CredentialModel.id == credential_id)
        )
        if credential is None:
            return None

        port = self._session.scalar(
            select(PortModel).where(
                (PortModel.id == access_point) | (PortModel.name == access_point),
                PortModel.active.is_(True),
            )
        )
        if port is None or port.location is None or credential.user is None:
            return None

        user = credential.user
        rule = user.access_rule
        domain_rule = None
        if rule is not None:
            domain_rule = AccessRule(
                weekdays=frozenset(rule.weekdays),
                start_time=rule.start_time,
                end_time=rule.end_time,
                access_points=frozenset(rule.access_points),
            )

        active_visits = self._session.scalars(
            select(VisitModel).where(
                VisitModel.visitor_id == user.id,
                VisitModel.active.is_(True),
                VisitModel.valid_from <= at,
                VisitModel.valid_to >= at,
            )
        ).all()
        visit_location_ids = frozenset(
            link.location_id for visit in active_visits for link in visit.locations
        )
        user_location_ids = frozenset(link.location_id for link in user.locations)
        last_direction = self._get_last_direction(
            location_id=port.location.id,
            user_id=user.id,
            credential_id=credential.id,
        )

        return AccessAuthorization(
            subject=AccessSubject(
                user_id=user.id,
                active=user.active,
                rule=domain_rule,
                is_visitor=user.role == "visitante",
            ),
            credential=AccessCredential(
                credential_id=credential.id,
                registered=True,
                active=credential.active,
                valid_from=credential.valid_from,
                valid_to=credential.valid_to,
                credits=credential.credits,
            ),
            location=AccessLocation(
                location_id=port.location.id,
                max_capacity=port.location.max_capacity,
                current_capacity=port.location.current_capacity,
                anti_passback_enabled=port.location.anti_passback_enabled,
            ),
            access_point=port.id,
            at=at,
            direction=direction,
            subject_location_ids=user_location_ids,
            visit_active=bool(active_visits),
            visit_location_ids=visit_location_ids,
            last_direction=last_direction,
        )

    def _get_last_direction(
        self,
        location_id: str,
        user_id: str,
        credential_id: str,
    ) -> AccessDirection | None:
        latest = self._session.scalar(
            select(AntiPassbackStateModel)
            .where(
                AntiPassbackStateModel.local_id == location_id,
                or_(
                    (AntiPassbackStateModel.subject_type == "user")
                    & (AntiPassbackStateModel.subject_id == user_id),
                    (AntiPassbackStateModel.subject_type == "credential")
                    & (AntiPassbackStateModel.subject_id == credential_id),
                ),
            )
            .order_by(desc(AntiPassbackStateModel.occurred_at), desc(AntiPassbackStateModel.id))
            .limit(1)
        )
        if latest is None:
            return None
        if latest.state == "Inside":
            return AccessDirection.ENTRANCE
        if latest.state == "Outside":
            return AccessDirection.EXIT
        return None

    def record_access_state(
        self,
        local_id: str,
        subject_id: str,
        credential_id: str,
        direction: AccessDirection,
        occurred_at: datetime,
    ) -> None:
        if direction is AccessDirection.BIDIRECTIONAL:
            return
        self._session.add(
            AntiPassbackStateModel(
                local_id=local_id,
                subject_type="user",
                subject_id=subject_id,
                state="Inside" if direction is AccessDirection.ENTRANCE else "Outside",
                occurred_at=occurred_at,
            )
        )

    def open_access_point(self, access_point: str, occurred_at: datetime) -> None:
        port = self._session.scalar(
            select(PortModel).where(
                (PortModel.id == access_point) | (PortModel.name == access_point),
                PortModel.active.is_(True),
            )
        )
        if port is None:
            return
        duration = port.open_time if port.open_time is not None and port.open_time > 0 else 5
        port.relay_active = True
        port.relay_expires_at = occurred_at + timedelta(seconds=duration)

    def consume_credential_credit(self, credential_id: str) -> None:
        credential = self._session.get(CredentialModel, credential_id)
        if credential is not None and credential.credits is not None and credential.credits > 0:
            credential.credits -= 1

    def get_authorization_by_value(
        self,
        value: str,
        credential_type: str,
        access_point: str,
        at: datetime,
        direction: AccessDirection,
    ) -> AccessAuthorization | None:
        credential = self._session.scalar(
            select(CredentialModel).where(
                CredentialModel.credential_type == credential_type,
                CredentialModel.lookup_hash == hash_lookup_value(value),
            )
        )
        if credential is None:
            return None
        return self.get_authorization(credential.id, access_point, at, direction)


class SqlAlchemyUserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> UserModel | None:
        return self._session.scalar(select(UserModel).where(UserModel.email == email.lower()))

    def get_by_id(self, user_id: str) -> UserModel | None:
        return self._session.get(UserModel, user_id)


class SqlAlchemyAccessAttemptRepository(AccessAttemptRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, attempt: AccessAttempt) -> AccessAttempt:
        user_name = attempt.user_name
        if user_name is None and attempt.user_id != "unknown":
            user = self._session.get(UserModel, attempt.user_id)
            user_name = user.name if user is not None else None
        record = AccessAttemptModel(
            user_id=attempt.user_id,
            access_point=attempt.access_point,
            occurred_at=attempt.occurred_at,
            decision=attempt.decision.value,
            denial_reason=attempt.denial_reason.value,
            user_name=user_name,
            origin=attempt.origin,
            direction=attempt.direction.value,
            idempotency_key=attempt.idempotency_key,
        )
        self._session.add(record)
        self._session.commit()
        return replace(attempt, id=record.id, user_name=user_name)

    def find_by_idempotency_key(self, key: str) -> AccessAttempt | None:
        record = self._session.scalar(
            select(AccessAttemptModel).where(AccessAttemptModel.idempotency_key == key)
        )
        if record is None:
            return None
        return AccessAttempt(
            user_id=record.user_id,
            access_point=record.access_point,
            occurred_at=record.occurred_at,
            decision=AccessDecision(record.decision),
            denial_reason=DenialReason(record.denial_reason),
            id=record.id,
            user_name=record.user_name,
            origin=record.origin or "validation",
            direction=AccessDirection(record.direction or AccessDirection.BIDIRECTIONAL.value),
            idempotency_key=record.idempotency_key,
        )

    def list_recent(self, limit: int = 50) -> list[AccessAttemptModel]:
        statement = (
            select(AccessAttemptModel)
            .order_by(desc(AccessAttemptModel.occurred_at), desc(AccessAttemptModel.id))
            .limit(limit)
        )
        return list(self._session.scalars(statement))
