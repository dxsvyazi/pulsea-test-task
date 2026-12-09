from dataclasses import dataclass

from pulsea.application.ports.plans import IPlansProvider
from pulsea.application.ports.uow import IUnitOfWork
from pulsea.domain.entities.plan import Plan
from pulsea.domain.services.plan import PlanService
from pulsea.domain.value_objects.plan import PlanDuration, PlanName, PlanPrice, SessionAllowance


@dataclass(frozen=True, slots=True)
class SeedPlans:
  uow: IUnitOfWork
  plans: PlanService
  plans_provider: IPlansProvider

  async def execute(self) -> None:
    configured_plans = self.plans_provider()

    async with self.uow.begin(write=True):
      for raw_plan in configured_plans:
        plan = Plan(
          id=raw_plan["id"],
          name=PlanName(value=raw_plan["name"]),
          session_allowance=SessionAllowance(value=raw_plan["session_allowance"]),
          duration_days=PlanDuration(value=raw_plan["duration_days"]),
          price_rubles=PlanPrice(value=raw_plan["price_rubles"]),
        )

        await self.plans.seed(plan)


@dataclass(frozen=True, slots=True)
class ListPlans:
  uow: IUnitOfWork
  plans: PlanService

  async def execute(self) -> list[Plan]:
    async with self.uow.begin():
      return await self.plans.list_all()
