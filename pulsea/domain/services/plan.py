from dataclasses import dataclass

from pulsea.domain.entities.plan import Plan
from pulsea.domain.ports.repositories.plan import IPlanRepository


@dataclass(frozen=True, slots=True)
class PlanService:
  repository: IPlanRepository

  async def seed(self, plan: Plan) -> None:
    await self.repository.seed((plan,))

  async def get(self, plan_id: int) -> Plan | None:
    return await self.repository.get(plan_id)

  async def list_all(self) -> list[Plan]:
    return await self.repository.list_all()
