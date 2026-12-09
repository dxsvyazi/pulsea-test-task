from pulsea.api.v1.schemas.membership import MembershipResponse, PurchaseMembershipRequest
from pulsea.application.commands.membership import PurchaseMembershipCommand
from pulsea.domain.entities.membership import Membership


def request_to_command(request: PurchaseMembershipRequest, *, client_id: int) -> PurchaseMembershipCommand:
  return PurchaseMembershipCommand(client_id=client_id, plan_id=request.plan_id)


def domain_to_response(membership: Membership) -> MembershipResponse:
  assert membership.id is not None
  return MembershipResponse(
    id=membership.id,
    client_id=membership.client_id,
    plan_id=membership.plan_id,
    purchase_date=membership.purchase_date,
    last_valid_date=membership.last_valid_date,
    remaining_sessions=membership.remaining_sessions.value,
  )
