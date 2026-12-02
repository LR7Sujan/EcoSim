from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import PROJECT_ROOT, Settings
from .data_routes import data_router
from .datasets import DatasetStore
from .environment.analytics_routes import analytics_router
from .environment.routes import environment_router
from .environment.store import EnvironmentalStore
from .geography.routes import geography_router
from .geography.store import GeographyStore
from .regional_baselines import RegionalBaselines
from .report_routes import report_router
from .scenario_routes import scenario_router
from .scenario_store import create_scenario_store
from .simulation_routes import simulation_router


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["ecosim-api"] = "ecosim-api"


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(title="EcoSim API", version="0.1.0")
    allow_headers = ["Content-Type", "X-Admin-Token"] if settings.admin_token else ["Content-Type"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=settings.cors_origin_regex,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=allow_headers,
    )

    @app.get("/api/health")
    def health() -> HealthResponse:
        return HealthResponse()

    store = DatasetStore(PROJECT_ROOT / "backend" / "data", settings.import_path)
    app.include_router(data_router(store, admin_token=settings.admin_token))
    geography = GeographyStore(settings.geography_db_path, PROJECT_ROOT / "backend/data/geography/india.json")
    environment = EnvironmentalStore(settings.environment_db_path, geography,
                                     PROJECT_ROOT / "backend/data/environment/observations.jsonl")
    app.include_router(geography_router(geography, store, environment))
    app.include_router(environment_router(environment, store))
    scenarios = create_scenario_store(settings.scenario_db_path, settings.database_url)
    regional = RegionalBaselines(geography, environment, store, settings.baseline_area_partitions)
    app.include_router(analytics_router(environment, regional))
    app.include_router(simulation_router(store, scenarios, regional))
    app.include_router(scenario_router(store, scenarios, regional))
    app.include_router(report_router(scenarios))
    return app


app = create_app()
