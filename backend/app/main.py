from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings as app_settings
from app.database import Base, engine
from app.models import entities  # noqa: F401
from app.routers import (
    allocations,
    assets,
    audit,
    auth,
    categories,
    dashboard,
    departments,
    depreciation,
    disposals,
    maintenance,
    reports,
    roles,
    settings as settings_router,
    transfers,
    users,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=app_settings.APP_NAME,
    version=app_settings.APP_VERSION,
    description="University Asset Management System REST API",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Health"])
def root():
    return {
        "name": app_settings.APP_NAME,
        "version": app_settings.APP_VERSION,
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


for router in (
    auth.router,
    users.router,
    roles.router,
    categories.router,
    departments.router,
    assets.router,
    allocations.router,
    transfers.router,
    depreciation.router,
    maintenance.router,
    disposals.router,
    dashboard.router,
    reports.router,
    audit.router,
    settings_router.router,
):
    app.include_router(router, prefix=app_settings.API_PREFIX)
