from __future__ import annotations

import argparse
from dataclasses import dataclass
from uuid import uuid4

from sqlalchemy.orm import Session

from app.domain.access import UserRole
from app.infrastructure.database import SessionLocal, init_db
from app.infrastructure.models import UserModel
from app.infrastructure.security import hash_password


@dataclass(frozen=True)
class SeedAccount:
    name: str
    email: str
    password: str
    role: UserRole


DEFAULT_ACCOUNTS = (
    SeedAccount("Portana Administrator", "admin@portana.local", "Admin@12345", UserRole.ADMIN),
    SeedAccount("Portana Gatekeeper", "porteiro@portana.local", "Porteiro@12345", UserRole.PORTEIRO),
    SeedAccount("Portana Resident", "morador@portana.local", "Morador@12345", UserRole.MORADOR),
)


def seed_accounts(session: Session, accounts: tuple[SeedAccount, ...] = DEFAULT_ACCOUNTS) -> int:
    """Create missing test accounts and leave existing accounts untouched."""

    created = 0
    for account in accounts:
        email = account.email.strip().lower()
        if session.query(UserModel).filter_by(email=email).one_or_none() is not None:
            continue
        session.add(
            UserModel(
                id=str(uuid4()),
                name=account.name,
                email=email,
                password_hash=hash_password(account.password),
                role=account.role.value,
                active=True,
            )
        )
        created += 1
    session.commit()
    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Create Portana's default development accounts.")
    parser.parse_args()
    init_db()
    with SessionLocal() as session:
        created = seed_accounts(session)
    print(f"Seed completed: {created} account(s) created; existing accounts were preserved.")


if __name__ == "__main__":
    main()
