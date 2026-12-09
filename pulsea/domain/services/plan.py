from dataclasses import dataclass

from pulsea.domain.entities.plan import Plan
from pulsea.domain.exceptions.plan import PlanNotFound
from pulsea.domain.ports.repositories.plan import IPlanRepository


@dataclass(frozen=True, slots=True)
class PlanService:
  repository: IPlanRepository

  async def seed(self, plan: Plan) -> None:
    await self.repository.seed((plan,))

  async def get(self, plan_id: int) -> Plan:
    plan = await self.repository.get(plan_id)

    if plan is None:
      raise PlanNotFound

    return plan

  async def list_all(self) -> list[Plan]:
    return await self.repository.list_all()
