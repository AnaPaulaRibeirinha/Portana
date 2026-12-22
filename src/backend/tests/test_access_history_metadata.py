from datetime import datetime, time

from sqlalchemy.orm import sessionmaker

from app.application.access_service import AccessService
from app.domain.access import AccessDirection, AccessDecision
from app.infrastructure.adapters import LoggingAccessEventPublisher, LoggingNotificationSender
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import (
    AccessAttemptModel,
    AccessRuleModel,
    CredentialModel,
    LocationModel,
    PortModel,
    UserLocationModel,
    UserModel,
)
from app.infrastructure.repositories import (
    SqlAlchemyAccessAttemptRepository,
    SqlAlchemyAuthorizationContextRepository,
    SqlAlchemySubjectRepository,
)


def _service(session) -> AccessService:
    return AccessService(
        subjects=SqlAlchemySubjectRepository(session),
        attempts=SqlAlchemyAccessAttemptRepository(session),
        events=LoggingAccessEventPublisher(),
        notifications=LoggingNotificationSender(),
        authorizations=SqlAlchemyAuthorizationContextRepository(session),
    )


def test_allowed_validation_returns_id_metadata_and_consumes_one_credit() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        user = UserModel(
            id="user-1",
            name="Ana",
            email="ana@example.com",
            password_hash="hash",
            role="morador",
            access_rule=AccessRuleModel(
                weekdays=[0], start_time=time(8), end_time=time(18), access_points=["port-1"]
            ),
        )
        location = LocationModel(id="local-1", name="Main local")
        user.locations.append(UserLocationModel(location=location))
        user.credentials.append(
            CredentialModel(
                id="credential-1",
                credential_type="card",
                value_hash="hash-card",
                value_salt="salt",
                credits=2,
            )
        )
        session.add_all([user, location, PortModel(id="port-1", name="Gate", location=location)])
        session.commit()

        attempt = _service(session).authorize_credential(
            "credential-1",
            "port-1",
            datetime(2026, 12, 21, 10),
            AccessDirection.ENTRANCE,
        )
        stored = session.get(AccessAttemptModel, attempt.id)
        credential = session.get(CredentialModel, "credential-1")

    assert attempt.id is not None
    assert attempt.user_name == "Ana"
    assert attempt.origin == "validation"
    assert attempt.direction is AccessDirection.ENTRANCE
    assert stored is not None
    assert stored.user_name == "Ana"
    assert stored.direction == "entrance"
    assert credential is not None and credential.credits == 1
    engine.dispose()


def test_simulation_is_marked_without_consuming_credits() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        session.add(
            UserModel(
                id="user-1",
                name="Ana",
                email="ana@example.com",
                password_hash="hash",
                role="morador",
            )
        )
        session.commit()
        attempt = _service(session).simulate("user-1", "port-1", datetime(2026, 12, 21, 10))

    assert attempt.id is not None
    assert attempt.origin == "simulation"
    assert attempt.direction is AccessDirection.BIDIRECTIONAL
    assert attempt.decision is AccessDecision.OUTSIDE_SCHEDULE
    engine.dispose()


def test_simulation_request_accepts_idempotency_key() -> None:
    from app.api.routes import AccessSimulationRequest

    request = AccessSimulationRequest(
        user_id="user-1",
        access_point="port-1",
        idempotency_key="simulation-1",
    )

    assert request.idempotency_key == "simulation-1"


def test_repeated_validation_with_same_key_does_not_debit_twice() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        user = UserModel(
            id="user-1",
            name="Ana",
            email="ana@example.com",
            password_hash="hash",
            role="morador",
            access_rule=AccessRuleModel(
                weekdays=[0], start_time=time(8), end_time=time(18), access_points=["port-1"]
            ),
        )
        location = LocationModel(id="local-1", name="Main local")
        user.locations.append(UserLocationModel(location=location))
        user.credentials.append(
            CredentialModel(
                id="credential-1",
                credential_type="card",
                value_hash="hash-card",
                value_salt="salt",
                credits=2,
            )
        )
        session.add_all([user, location, PortModel(id="port-1", name="Gate", location=location)])
        session.commit()
        service = _service(session)

        first = service.authorize_credential(
            "credential-1",
            "port-1",
            datetime(2026, 12, 21, 10),
            AccessDirection.ENTRANCE,
            "request-1",
        )
        second = service.authorize_credential(
            "credential-1",
            "port-1",
            datetime(2026, 12, 21, 10),
            AccessDirection.ENTRANCE,
            "request-1",
        )
        credential = session.get(CredentialModel, "credential-1")

    assert first.id == second.id
    assert credential is not None and credential.credits == 1
    engine.dispose()
