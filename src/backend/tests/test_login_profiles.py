import pytest
from fastapi import HTTPException
from sqlalchemy.orm import sessionmaker

from app.api.auth import LoginRequest, _login
from app.domain.access import UserRole
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import UserModel
from app.infrastructure.security import hash_password


def test_login_rejects_visitor_profile_for_the_app() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        session.add(
            UserModel(
                id="visitor-1",
                name="Visitor",
                email="visitor@example.com",
                password_hash=hash_password("Visitor@123"),
                role=UserRole.VISITANTE.value,
                active=True,
            )
        )
        session.commit()

        with pytest.raises(HTTPException) as error:
            _login(LoginRequest(email="visitor@example.com", password="Visitor@123"), session)

    assert error.value.status_code == 403
    engine.dispose()
