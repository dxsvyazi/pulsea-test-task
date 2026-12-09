from pydantic import SecretStr

from pulsea.project.configs import CustomBaseSettings


class DatabaseSettings(CustomBaseSettings):
  pulsea_database_url: SecretStr
