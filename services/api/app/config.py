"""Runtime configuration, loaded from the environment.

Nothing here has a real secret default. Secrets come from the environment
(.env locally, a secret manager in the cloud). See .env.example at the repo root.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RECURVE_",
        env_file=".env",
        extra="ignore",
    )

    # app-metadata Postgres (the control plane)
    database_url: str = "postgresql+psycopg://recurve:recurve@localhost:5432/recurve"

    # local warehouse. DuckDB file, swapped for BigQuery in a live deploy
    warehouse_path: str = "data/local/recurve.duckdb"

    # metrics_mode controls how read-only dashboard endpoints load data.
    # "static" is for the hosted demo. "duckdb" is for local pipeline proof.
    metrics_mode: str = "static"
    static_metrics_path: str = "services/api/app/static/demo_metrics.json"

    # Fernet key used to encrypt connection credentials at rest.
    # See .env.example for the one-liner that generates a key.
    fernet_key: str = ""

    # CORS. The Next.js app origin(s) allowed to call this API
    allowed_origins: list[str] = ["http://localhost:3000"]

    environment: str = "local"


@lru_cache
def get_settings() -> Settings:
    return Settings()
