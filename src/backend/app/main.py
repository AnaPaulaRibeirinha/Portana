from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.api.access_attempts import router as access_attempts_router
from app.api.auth import router as auth_router
from app.api.access_rules import router as access_rules_router
from app.api.credentials import router as credentials_router
from app.api.controller import router as controller_router
from app.api.controller_credentials import router as controller_credentials_router
from app.api.controller_ports import router as controller_ports_router
from app.api.event_logs import router as event_logs_router
from app.api.facial import device_router as facial_device_router
from app.api.facial import router as facial_router
from app.api.commands import router as commands_router
from app.api.anti_passback import router as anti_passback_router
from app.api.locations import router as locations_router
from app.api.lpr import router as lpr_router
from app.api.provisioning import router as provisioning_router
from app.api.ports import router as ports_router
from app.api.visits import router as visits_router
from app.api.routes import router
from app.api.users import router as users_router
from app.config import get_settings
from app.infrastructure.database import init_db

settings = get_settings()
@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],

)
app.include_router(router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(access_rules_router)
app.include_router(access_attempts_router)
app.include_router(credentials_router)
app.include_router(controller_router)
app.include_router(controller_credentials_router)
app.include_router(controller_ports_router)
app.include_router(event_logs_router)
app.include_router(facial_router)
app.include_router(facial_device_router)
app.include_router(commands_router)
app.include_router(anti_passback_router)
app.include_router(locations_router)
app.include_router(lpr_router)
app.include_router(provisioning_router)
app.include_router(ports_router)
app.include_router(visits_router)


@app.get("/", include_in_schema=False)
def redirect_to_docs() -> RedirectResponse:
    return RedirectResponse(url="/docs", status_code=307)
