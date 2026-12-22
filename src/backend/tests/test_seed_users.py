from sqlalchemy.orm import sessionmaker

from app.cli.seed_users import DEFAULT_ACCOUNTS, seed_accounts
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import UserModel


def test_seed_accounts_is_idempotent_and_preserves_existing_users() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        first = seed_accounts(session)
        second = seed_accounts(session)

        assert first == 3
        assert second == 0
        assert session.query(UserModel).count() == 3
        assert all(len(account.password) >= 8 for account in DEFAULT_ACCOUNTS)

    engine.dispose()
