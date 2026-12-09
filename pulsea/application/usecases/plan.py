from dataclasses import dataclass

from pulsea.application.ports.uow import IUnitOfWork
from pulsea.domain.entities.plan import Plan
from pulsea.domain.services.plan import PlanService
from pulsea.domain.value_objects.plan import PlanDuration, PlanName, PlanPrice, SessionAllowance

_DEFAULT_PLAN_TERMS = (
  (1, "Разовое", 1, 7, 1000),
  (2, "8 занятий", 8, 30, 6000),
  (3, "Безлимит", None, 30, 9000),
)


@dataclass(frozen=True, slots=True)
class SeedPlans:
  uow: IUnitOfWork
  plans: PlanService

  async def execute(self) -> None:
    async with self.uow.begin(write=True):
      for plan_id, name, sessions, days, price in _DEFAULT_PLAN_TERMS:
        plan = Plan(
          id=plan_id,
          name=PlanName(value=name),
          session_allowance=SessionAllowance(value=sessions),
          duration_days=PlanDuration(value=days),
          price_rubles=PlanPrice(value=price),
        )
        await self.plans.seed(plan)


@dataclass(frozen=True, slots=True)
class ListPlans:
  uow: IUnitOfWork
  plans: PlanService

  async def execute(self) -> list[Plan]:
    async with self.uow.begin():
      return await self.plans.list_all()
