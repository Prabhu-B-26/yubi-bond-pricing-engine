"""Application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# Repository root = two levels up from this file (src/bond_engine/config.py)
REPO_ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class Settings:
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_log_level: str = "info"
    cors_origins: list[str] = field(default_factory=lambda: [
        "http://localhost:5173",
        "http://localhost:3000",
    ])
    data_dir: Path = REPO_ROOT / "data"

    @classmethod
    def from_env(cls) -> "Settings":
        origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
        return cls(
            app_host=os.environ.get("APP_HOST", "0.0.0.0"),
            app_port=int(os.environ.get("APP_PORT", "8000")),
            app_log_level=os.environ.get("APP_LOG_LEVEL", "info"),
            cors_origins=[o.strip() for o in origins.split(",") if o.strip()],
            data_dir=Path(os.environ.get("DATA_DIR", str(REPO_ROOT / "data"))),
        )
