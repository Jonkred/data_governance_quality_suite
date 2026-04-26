from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://governance:governance@localhost:5432/governance"
    dataset_url: str = "https://raw.githubusercontent.com/plotly/datasets/master/global_super_store_orders.tsv"
    data_dir: str = "data"
    reports_dir: str = "reports"
    amundsen_base_url: str = "http://localhost:5000"
    subject_sla_days: int = 30
    retention_days: int = 8000

    model_config = SettingsConfigDict(env_file=".env", env_prefix="DGQS_", extra="ignore")

    @property
    def data_path(self) -> Path:
        return Path(self.data_dir)

    @property
    def reports_path(self) -> Path:
        return Path(self.reports_dir)
