from datetime import datetime, time

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database import Base


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False)
    access_rule: Mapped["AccessRuleModel | None"] = relationship(back_populates="user", uselist=False)
    credentials: Mapped[list["CredentialModel"]] = relationship(back_populates="user")
    locations: Mapped[list["UserLocationModel"]] = relationship(back_populates="user")
    visits: Mapped[list["VisitModel"]] = relationship(back_populates="visitor")


class CredentialModel(Base):
    __tablename__ = "credentials"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    credential_type: Mapped[str] = mapped_column(String(30), nullable=False)
    value_hash: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    lookup_hash: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    value_salt: Mapped[str] = mapped_column(String(255), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    valid_from: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    valid_to: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    credits: Mapped[int | None] = mapped_column(Integer, nullable=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    user: Mapped[UserModel | None] = relationship(back_populates="credentials")


class LocationModel(Base):
    __tablename__ = "locations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    max_capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    current_capacity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    anti_passback_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    anti_passback_reset_time: Mapped[str | None] = mapped_column(String(5), nullable=True)
    ports: Mapped[list["PortModel"]] = relationship(back_populates="location")
    users: Mapped[list["UserLocationModel"]] = relationship(back_populates="location")
    visit_links: Mapped[list["VisitLocationModel"]] = relationship(back_populates="location")


class UserLocationModel(Base):
    __tablename__ = "user_locations"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    location_id: Mapped[str] = mapped_column(ForeignKey("locations.id", ondelete="CASCADE"), primary_key=True)
    user: Mapped[UserModel] = relationship(back_populates="locations")
    location: Mapped[LocationModel] = relationship(back_populates="users")


class PortModel(Base):
    __tablename__ = "ports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    direction: Mapped[str] = mapped_column(String(20), nullable=False, default="bidirectional")
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    location_id: Mapped[str | None] = mapped_column(ForeignKey("locations.id", ondelete="SET NULL"), nullable=True)
    network_address: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    wiegand_number: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    open_time: Mapped[int | None] = mapped_column(Integer, nullable=True, default=5)
    relay_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    auxiliary_relay_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    relay_expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    location: Mapped[LocationModel | None] = relationship(back_populates="ports")


class AntiPassbackStateModel(Base):
    __tablename__ = "anti_passback_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    local_id: Mapped[str] = mapped_column(ForeignKey("locations.id", ondelete="CASCADE"), index=True)
    subject_type: Mapped[str] = mapped_column(String(20), index=True)
    subject_id: Mapped[str] = mapped_column(String(36), index=True)
    state: Mapped[str | None] = mapped_column(String(10), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class VisitModel(Base):
    __tablename__ = "visits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    visitor_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    valid_from: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    valid_to: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    visitor: Mapped[UserModel] = relationship(back_populates="visits")
    locations: Mapped[list["VisitLocationModel"]] = relationship(back_populates="visit")


class VisitLocationModel(Base):
    __tablename__ = "visit_locations"

    visit_id: Mapped[str] = mapped_column(ForeignKey("visits.id", ondelete="CASCADE"), primary_key=True)
    location_id: Mapped[str] = mapped_column(ForeignKey("locations.id", ondelete="CASCADE"), primary_key=True)
    visit: Mapped[VisitModel] = relationship(back_populates="locations")
    location: Mapped[LocationModel] = relationship(back_populates="visit_links")


class AccessRuleModel(Base):
    __tablename__ = "access_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    weekdays: Mapped[list[int]] = mapped_column(JSON, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    access_points: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    user: Mapped[UserModel] = relationship(back_populates="access_rule")


class AccessAttemptModel(Base):
    __tablename__ = "access_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    access_point: Mapped[str] = mapped_column(String(80), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    decision: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    denial_reason: Mapped[str] = mapped_column(String(60), index=True, nullable=False, default="none")
    user_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    origin: Mapped[str | None] = mapped_column(String(20), nullable=True)
    direction: Mapped[str | None] = mapped_column(String(20), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)

    @property
    def authorized_access(self) -> bool:
        return self.decision == "allowed"
