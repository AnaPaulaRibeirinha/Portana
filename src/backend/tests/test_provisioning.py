from sqlalchemy.orm import sessionmaker

from app.api.provisioning import BulkProvisioningRequest, apply_bulk_provisioning, export_bulk_provisioning
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import (
    CredentialModel,
    LocationModel,
    PortModel,
    UserModel,
    VisitLocationModel,
    VisitModel,
)


def test_bulk_provisioning_exports_supported_controller_state() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        location = LocationModel(id="local-1", name="Main local", max_capacity=20)
        user = UserModel(
            id="user-1",
            name="Ana",
            email="ana@example.com",
            password_hash="hash",
            role="morador",
        )
        session.add_all(
            [
                location,
                user,
                PortModel(id="port-1", name="Main gate", direction="entrance", location=location),
                CredentialModel(
                    id="credential-1",
                    credential_type="card",
                    value_hash="hash-card",
                    lookup_hash="lookup-card",
                    value_salt="salt",
                    user=user,
                ),
            ]
        )
        session.commit()

        response = export_bulk_provisioning(session)

    assert response["success"] is True
    assert response["data"]["Locals"][0]["Id"] == "local-1"
    assert response["data"]["Ports"][0]["LocalId"] == "local-1"
    assert response["data"]["Credentials"][0]["Value"] is None
    engine.dispose()


def test_bulk_provisioning_upserts_supported_records_atomically() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        response = apply_bulk_provisioning(
            BulkProvisioningRequest(
                Locals=[{"Id": "local-1", "Name": "Main local", "MaxCapacity": 30}],
                Users=[
                    {
                        "Id": "user-1",
                        "Name": "Ana",
                        "Email": "ana@example.com",
                        "UserType": "Resident",
                    }
                ],
                Ports=[
                    {
                        "Id": "port-1",
                        "Name": "Main gate",
                        "LocalId": "local-1",
                        "Direction": "Entrance",
                        "OpenTime": 8,
                        "WiegandNumber": 7,
                    }
                ],
                Credentials=[
                    {
                        "Id": "credential-1",
                        "UserId": "user-1",
                        "CredentialType": "Card",
                        "Value": "123456",
                    }
                ],
                UserLocals=[{"UserId": "user-1", "LocalId": "local-1"}],
                Visits=[
                    {
                        "Id": "visit-1",
                        "VisitorId": "user-1",
                        "ValidFrom": "2026-01-01T08:00:00",
                        "ValidTo": "2026-01-01T18:00:00",
                    }
                ],
                VisitLocals=[{"VisitId": "visit-1", "LocalId": "local-1"}],
            ),
            session,
        )

        assert response["success"] is True
        assert response["data"]["records_processed"] == 7
        assert session.get(LocationModel, "local-1") is not None
        assert session.get(UserModel, "user-1") is not None
        assert session.get(PortModel, "port-1").open_time == 8
        assert session.get(PortModel, "port-1").wiegand_number == 7
        assert session.get(CredentialModel, "credential-1").lookup_hash is not None
        assert session.get(VisitModel, "visit-1").active is True
        assert session.get(VisitLocationModel, ("visit-1", "local-1")) is not None

    engine.dispose()
