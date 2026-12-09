from dataclasses import dataclass

from pulsea.domain.entities.membership import Membership
from pulsea.domain.errors import ActiveMembershipExists
from pulsea.domain.ports.repositories.membership import IMembershipRepository


@dataclass(frozen=True, slots=True)
class MembershipService:
  repository: IMembershipRepository

  async def purchase(self, membership: Membership) -> Membership:
    """Persist a purchase within a write transaction that serializes competing purchases."""
    active = await self.repository.get_active(membership.client_id, on=membership.purchase_date)

    if active is not None:
      raise ActiveMembershipExists

    return await self.repository.add(membership)
