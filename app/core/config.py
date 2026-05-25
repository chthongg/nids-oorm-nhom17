from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+psycopg://postgres:CHANGE_ME@localhost:5433/nids_oorm"
    )

    db_pool_size: int = 5
    db_max_overflow: int = 5
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800
    db_pool_pre_ping: bool = True

    model_artifact_path: str = "models/random_forest_model.pkl"
    scaler_path: str = "datasets/processed/scaler.pkl"
    label_encoder_path: str = "datasets/processed/label_encoder.pkl"
    feature_names_path: str = "models/feature_names.pkl"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
