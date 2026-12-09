from pulsea.api.v1.schemas.plan import PlanResponse
from pulsea.domain.entities.plan import Plan


def domain_to_response(plan: Plan) -> PlanResponse:
  return PlanResponse(
    id=plan.id,
    name=plan.name.value,
    session_allowance=plan.session_allowance.value,
    duration_days=plan.duration_days.value,
    price_rubles=plan.price_rubles.value,
  )
