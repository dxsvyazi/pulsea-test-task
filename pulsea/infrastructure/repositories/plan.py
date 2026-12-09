from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from pulsea.domain.entities.plan import Plan
from pulsea.domain.repositories import IPlanRepository
from pulsea.infrastructure.mappers.plan import domain_to_orm, orm_to_domain
from pulsea.infrastructure.models.plan import PlanORM
from pulsea.infrastructure.repositories.base import SessionRepository


class PlanRepository(SessionRepository, IPlanRepository):
  async def get(self, plan_id: int) -> Plan | None:
    row = await self.session.get(PlanORM, plan_id)
    return orm_to_domain(row) if row is not None else None

  async def list_all(self) -> list[Plan]:
    rows = await self.session.scalars(select(PlanORM).order_by(PlanORM.id))
    return [orm_to_domain(row) for row in rows]

  async def seed(self, plans: Sequence[Plan]) -> None:
    if not plans:
      return

    values = [domain_to_orm(plan).dump() for plan in plans]
    statement = insert(PlanORM).values(values).on_conflict_do_nothing(index_elements=[PlanORM.id])
    await self.session.execute(statement)
