from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from pulsea.domain.entities.plan import Plan
from pulsea.domain.repositories import IPlanRepository
from pulsea.domain.value_objects.plan import PlanDuration, PlanName, PlanPrice, SessionAllowance
from pulsea.infrastructure.models.plan import PlanORM
from pulsea.infrastructure.repositories.base import SessionRepository


def _to_domain(row: PlanORM) -> Plan:
  return Plan(
    id=row.id,
    name=PlanName(value=row.name),
    session_allowance=SessionAllowance(value=row.session_allowance),
    duration_days=PlanDuration(value=row.duration_days),
    price_rubles=PlanPrice(value=row.price_rubles),
  )


class PlanRepository(SessionRepository, IPlanRepository):
  async def get(self, plan_id: int) -> Plan | None:
    row = await self.session.get(PlanORM, plan_id)
    return _to_domain(row) if row is not None else None

  async def list_all(self) -> list[Plan]:
    rows = await self.session.scalars(select(PlanORM).order_by(PlanORM.id))
    return [_to_domain(row) for row in rows]

  async def seed(self, plans: Sequence[Plan]) -> None:
    if not plans:
      return

    values = [
      {
        "id": plan.id,
        "name": plan.name.value,
        "session_allowance": plan.session_allowance.value,
        "duration_days": plan.duration_days.value,
        "price_rubles": plan.price_rubles.value,
      }
      for plan in plans
    ]
    statement = insert(PlanORM).values(values).on_conflict_do_nothing(index_elements=[PlanORM.id])
    await self.session.execute(statement)
