from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import dashboard, health, pipeline, simulation
from app.config import get_settings
from app.core.logging import setup_logging
from app.workers.scheduler import start_scheduler, stop_scheduler

setup_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="Argentina FX Intelligence",
    description=(
        "Autonomous macroeconomic analysis system for EUR/ARS exchange decisions. "
        "Generates daily scores, forecasts, and actionable recommendations."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(dashboard.router)
app.include_router(simulation.router)
app.include_router(pipeline.router)


@app.get("/")
def root():
    return {
        "name": "Argentina FX Intelligence",
        "version": "1.0.0",
        "docs": "/docs",
        "dashboard": "/api/v1/dashboard",
    }
