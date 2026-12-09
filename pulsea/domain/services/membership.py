from dataclasses import dataclass
from datetime import date

from pulsea.domain.entities.membership import Membership
from pulsea.domain.exceptions.membership import ActiveMembershipExists
from pulsea.domain.ports.repositories.membership import IMembershipRepository


@dataclass(frozen=True, slots=True)
class MembershipService:
  repository: IMembershipRepository

  async def purchase(self, membership: Membership) -> Membership:
    """Persist a purchase within a write transaction that serializes competing purchases."""
    active = await self.get_active(membership.client_id, on=membership.purchase_date)

    if active is not None:
      raise ActiveMembershipExists

    return await self.repository.add(membership)

  async def get_active(self, client_id: int, *, on: date) -> Membership | None:
    return await self.repository.get_active(client_id, on=on)

  async def consume_session(self, membership: Membership, *, on: date) -> None:
    membership.consume_session(on=on)

    if membership.remaining_sessions.value is not None:
      await self.repository.update_remaining_sessions(membership)
