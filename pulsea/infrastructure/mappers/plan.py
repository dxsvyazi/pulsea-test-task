from pulsea.domain.entities.plan import Plan
from pulsea.domain.value_objects.plan import PlanDuration, PlanName, PlanPrice, SessionAllowance
from pulsea.infrastructure.models.plan import PlanORM


def orm_to_domain(row: PlanORM) -> Plan:
  return Plan(
    id=row.id,
    name=PlanName(value=row.name),
    session_allowance=SessionAllowance(value=row.session_allowance),
    duration_days=PlanDuration(value=row.duration_days),
    price_rubles=PlanPrice(value=row.price_rubles),
  )


def domain_to_orm(plan: Plan) -> PlanORM:
  return PlanORM(
    id=plan.id,
    name=plan.name.value,
    session_allowance=plan.session_allowance.value,
    duration_days=plan.duration_days.value,
    price_rubles=plan.price_rubles.value,
  )
