from dataclasses import dataclass

from pulsea.domain.entities.plan import Plan
from pulsea.domain.ports.repositories.plan import IPlanRepository


@dataclass(frozen=True, slots=True)
class PlanService:
  repository: IPlanRepository

  async def seed(self, plan: Plan) -> None:
    await self.repository.seed((plan,))
