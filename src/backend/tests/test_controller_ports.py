from sqlalchemy.orm import sessionmaker

from app.api.controller_ports import get_controller_port, list_controller_ports
from app.infrastructure.database import create_database_engine, init_db
from app.infrastructure.models import LocationModel, PortModel


def test_controller_ports_expose_state_and_location() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    init_db(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

    with SessionLocal() as session:
        location = LocationModel(id="local-1", name="Main local")
        session.add(
            PortModel(
                id="port-1",
                name="Main gate",
                direction="entrance",
                location=location,
                open_time=7,
                wiegand_number=7,
                relay_active=True,
            )
        )
        session.commit()

        listed = list_controller_ports(session)
        fetched = get_controller_port("port-1", session)

    assert listed["success"] is True
    assert listed["data"][0]["local_id"] == "local-1"
    assert listed["data"][0]["door_state"] == "Open"
    assert fetched["data"]["open_time"] == 7
    assert fetched["data"]["wiegand_number"] == 7
    engine.dispose()
