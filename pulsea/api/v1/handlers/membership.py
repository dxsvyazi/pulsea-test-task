from fastapi import APIRouter, status
from wireup import Injected
from wireup.integration.fastapi import WireupRoute

from pulsea.api.v1.mappers import membership as mapper
from pulsea.api.v1.parameters import ClientId
from pulsea.api.v1.schemas.membership import MembershipResponse, PurchaseMembershipRequest
from pulsea.application.usecases.membership import PurchaseMembership

router = APIRouter(prefix="/clients/{id}/memberships", tags=["memberships"], route_class=WireupRoute)


@router.post("", status_code=status.HTTP_201_CREATED)
async def purchase_membership(
  id: ClientId,
  payload: PurchaseMembershipRequest,
  purchase: Injected[PurchaseMembership],
) -> MembershipResponse:
  return mapper.domain_to_response(await purchase.execute(mapper.request_to_command(payload, client_id=id)))
