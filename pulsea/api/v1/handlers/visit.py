from fastapi import APIRouter, status
from wireup import Injected
from wireup.integration.fastapi import WireupRoute

from pulsea.api.v1.mappers import visit as mapper
from pulsea.api.v1.parameters import ClientId
from pulsea.api.v1.schemas.visit import RecordVisitResponse, VisitResponse
from pulsea.application.usecases.visit import ListVisits, RecordVisit

router = APIRouter(prefix="/clients/{id}/visits", tags=["visits"], route_class=WireupRoute)


@router.post("", status_code=status.HTTP_201_CREATED)
async def record_visit(id: ClientId, record: Injected[RecordVisit]) -> RecordVisitResponse:
  return RecordVisitResponse(remaining_sessions=await record.execute(id))


@router.get("")
async def list_visits(id: ClientId, listing: Injected[ListVisits]) -> list[VisitResponse]:
  return [mapper.domain_to_response(visit) for visit in await listing.execute(id)]
