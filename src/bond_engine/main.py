"""FastAPI application entrypoint."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from bond_engine.api.routes import bonds, market, meta
from bond_engine.config import Settings
from bond_engine.domain.exceptions import (
    BondEngineError,
    ConvergenceError,
    MarketDataError,
    PricingError,
    ScheduleError,
    UnsupportedFeatureError,
    ValidationError,
)

settings = Settings.from_env()

app = FastAPI(
    title="Yubi Bond Pricing Engine",
    version="1.0.0",
    description="High-precision fixed-income pricing engine: day counts, schedules, "
    "clean/dirty pricing, YTM, duration/convexity/DV01, scenarios, elasticity.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meta.router)
app.include_router(bonds.router)
app.include_router(market.router)


@app.exception_handler(ValidationError)
async def validation_handler(request: Request, exc: ValidationError):
    return JSONResponse(status_code=422, content={"error": "validation_error", "detail": str(exc)})


@app.exception_handler(UnsupportedFeatureError)
async def unsupported_handler(request: Request, exc: UnsupportedFeatureError):
    return JSONResponse(status_code=422, content={"error": "unsupported_feature", "detail": str(exc)})


@app.exception_handler(ScheduleError)
async def schedule_handler(request: Request, exc: ScheduleError):
    return JSONResponse(status_code=422, content={"error": "schedule_error", "detail": str(exc)})


@app.exception_handler(MarketDataError)
async def market_handler(request: Request, exc: MarketDataError):
    return JSONResponse(status_code=422, content={"error": "market_data_error", "detail": str(exc)})


@app.exception_handler(PricingError)
async def pricing_handler(request: Request, exc: PricingError):
    code = 422 if isinstance(exc, ConvergenceError) else 500
    return JSONResponse(status_code=code, content={"error": "pricing_error", "detail": str(exc)})


@app.exception_handler(BondEngineError)
async def engine_handler(request: Request, exc: BondEngineError):
    return JSONResponse(status_code=500, content={"error": "engine_error", "detail": str(exc)})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "bond_engine.main:app",
        host=settings.app_host,
        port=settings.app_port,
        log_level=settings.app_log_level,
    )
