from fastapi import APIRouter
from wireup import Injected
from wireup.integration.fastapi import WireupRoute

from pulsea.api.v1.mappers import plan as mapper
from pulsea.api.v1.schemas.plan import PlanResponse
from pulsea.application.usecases.plan import ListPlans

router = APIRouter(prefix="/plans", tags=["plans"], route_class=WireupRoute)


@router.get("")
async def list_plans(listing: Injected[ListPlans]) -> list[PlanResponse]:
  return [mapper.domain_to_response(plan) for plan in await listing.execute()]
