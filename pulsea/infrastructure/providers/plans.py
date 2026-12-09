from dataclasses import dataclass

from pydantic import TypeAdapter

from pulsea.application.ports.plans import RawPlan
from pulsea.project.configs.service import ServiceSettings

_PLANS_SCHEMA = TypeAdapter(list[RawPlan])


@dataclass(frozen=True, slots=True)
class JsonPlansProvider:
  settings: ServiceSettings

  def __call__(self) -> list[RawPlan]:
    contents = self.settings.plans_config_json.read_text(encoding="utf-8")

    return _PLANS_SCHEMA.validate_json(contents, strict=True)
