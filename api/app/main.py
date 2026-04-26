from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import catalog, compliance, gdpr, health, pii, quality
from app.core.config import get_settings
from app.db.base import Base, engine, session_scope
from app.models import domain  # noqa: F401
from app.services.dashboard_service import ensure_seed_data

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with session_scope() as db:
        ensure_seed_data(db)
    yield


app = FastAPI(title=settings.project_name, version="1.0.0", lifespan=lifespan)

cors_origins = [origin.strip() for origin in settings.cors_allow_origins.split(",") if origin.strip()]
if cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


app.include_router(health.router)
app.include_router(quality.router, prefix=settings.api_prefix)
app.include_router(pii.router, prefix=settings.api_prefix)
app.include_router(compliance.router, prefix=settings.api_prefix)
app.include_router(gdpr.router, prefix=settings.api_prefix)
app.include_router(catalog.router, prefix=settings.api_prefix)
