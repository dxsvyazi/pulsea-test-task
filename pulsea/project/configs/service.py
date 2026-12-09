from pathlib import Path

from pydantic_settings import SettingsConfigDict

from pulsea.project.configs import CustomBaseSettings


class ServiceSettings(CustomBaseSettings):
  model_config = SettingsConfigDict(env_prefix="SERVICE_")

  host: str = "127.0.0.1"
  port: int = 8000
  reload: bool = False
  workers: int = 1
  plans_config_json: Path = Path(__file__).resolve().parents[3] / "plans.json"
