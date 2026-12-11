from datetime import datetime, time

from sqlalchemy.orm import Session, sessionmaker

from app.application.ports import AccessAttempt
from app.domain.access import AccessDecision, AccessDirection
from app.infrastructure.database import Base, create_database_engine, init_db
from app.infrastructure.models import (
    AccessRuleModel,
    CredentialModel,
    LocationModel,
    PortModel,
    UserLocationModel,
    UserModel,
    VisitLocationModel,
    VisitModel,
)
from app.infrastructure.repositories import (
    SqlAlchemyAccessAttemptRepository,
    SqlAlchemyAuthorizationContextRepository,
    SqlAlchemySubjectRepository,
)


def test_sqlalchemy_repositories_round_trip() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        session.add(
            UserModel(
                id="u-1",
                name="Maria",
                email="maria@example.com",
                password_hash="hash",
                role="morador",
                active=True,
                access_rule=AccessRuleModel(
                    weekdays=[0],
                    start_time=time(8),
                    end_time=time(18),
                    access_points=["main"],
                ),
            )
        )
        session.commit()

        subject = SqlAlchemySubjectRepository(session).get_subject("u-1")
        assert subject is not None
        assert subject.rule is not None
        assert subject.rule.allows(datetime(2026, 11, 23, 10), "main")

        attempt = AccessAttempt("u-1", "main", datetime(2026, 11, 23, 10), AccessDecision.ALLOWED)
        SqlAlchemyAccessAttemptRepository(session).save(attempt)
        assert session.query(Base.metadata.tables["access_attempts"]).count() == 1

    engine.dispose()


def test_access_context_relationships_round_trip() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        user = UserModel(
            id="u-2",
            name="João",
            email="joao@example.com",
            password_hash="hash",
            role="morador",
            active=True,
            access_rule=AccessRuleModel(
                weekdays=[0],
                start_time=time(8),
                end_time=time(18),
                access_points=["port-1"],
            ),
        )
        location = LocationModel(
            id="loc-1",
            name="Garagem",
            max_capacity=20,
            anti_passback_enabled=True,
        )
        user.locations.append(UserLocationModel(location=location))
        user.credentials.append(
            CredentialModel(
                id="cred-1",
                credential_type="card",
                value_hash="hash-card-1",
                value_salt="salt",
            )
        )
        location.ports.append(PortModel(id="port-1", name="Entrada", direction="entrance"))
        visit = VisitModel(
            id="visit-1",
            visitor=user,
            valid_from=datetime(2026, 11, 23, 8),
            valid_to=datetime(2026, 11, 23, 18),
        )
        visit.locations.append(VisitLocationModel(location=location))
        session.add_all([user, location, visit])
        session.commit()

        stored = session.get(UserModel, "u-2")
        assert stored is not None
        assert stored.credentials[0].credential_type == "card"
        assert stored.locations[0].location.name == "Garagem"
        assert stored.visits[0].locations[0].location_id == "loc-1"
        assert location.ports[0].direction == "entrance"

        context = SqlAlchemyAuthorizationContextRepository(session).get_authorization(
            "cred-1", "port-1", datetime(2026, 11, 23, 10), AccessDirection.ENTRANCE
        )
        assert context is not None
        assert context.subject is not None
        assert context.subject.user_id == "u-2"
        assert context.location.location_id == "loc-1"
        assert context.last_direction is None

        repository = SqlAlchemyAuthorizationContextRepository(session)
        repository.record_access_state(
            local_id="loc-1",
            subject_id="u-2",
            credential_id="cred-1",
            direction=AccessDirection.ENTRANCE,
            occurred_at=datetime(2026, 11, 23, 10),
        )
        session.commit()
        updated_context = repository.get_authorization(
            "cred-1", "port-1", datetime(2026, 11, 23, 10, 1), AccessDirection.ENTRANCE
        )
        assert updated_context is not None
        assert updated_context.last_direction is AccessDirection.ENTRANCE

        repository.open_access_point("port-1", datetime(2026, 11, 23, 10, 1))
        session.commit()
        opened_port = session.get(PortModel, "port-1")
        assert opened_port is not None
        assert opened_port.relay_active is True
        assert opened_port.relay_expires_at == datetime(2026, 11, 23, 10, 1, 5)

    engine.dispose()
