from sqlalchemy.orm import sessionmaker

from app.api.provisioning import export_bulk_provisioning
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import CredentialModel, LocationModel, PortModel, UserModel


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
