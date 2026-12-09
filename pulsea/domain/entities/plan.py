from dataclasses import dataclass

from pulsea.domain.entities.base import BaseEntity
from pulsea.domain.value_objects.plan import PlanDuration, PlanName, PlanPrice, SessionAllowance


@dataclass(frozen=True, kw_only=True)
class Plan(BaseEntity[int]):
  name: PlanName
  session_allowance: SessionAllowance
  duration_days: PlanDuration
  price_rubles: PlanPrice
