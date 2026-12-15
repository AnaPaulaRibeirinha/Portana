from sqlalchemy.orm import sessionmaker

from app.api.controller_credentials import (
    activate_controller_credential,
    deactivate_controller_credential,
    list_controller_credentials,
)
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import CredentialModel


def test_controller_credentials_can_be_listed_and_toggled() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        session.add(
            CredentialModel(
                id="credential-1",
                credential_type="card",
                value_hash="hash",
                lookup_hash="lookup",
                value_salt="salt",
                active=True,
            )
        )
        session.commit()

        listed = list_controller_credentials(session)
        assert listed["success"] is True
        assert listed["data"][0]["is_enable"] is True

        deactivated = deactivate_controller_credential("credential-1", session)
        assert deactivated["data"]["is_enable"] is False

        activated = activate_controller_credential("credential-1", session)
        assert activated["data"]["is_enable"] is True

    engine.dispose()
