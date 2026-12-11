from dataclasses import dataclass
from datetime import date

from pulsea.domain.entities.membership import Membership
from pulsea.domain.exceptions.membership import ActiveMembershipExists
from pulsea.domain.ports.repositories.membership import IMembershipRepository


@dataclass(frozen=True, slots=True)
class MembershipService:
  repository: IMembershipRepository

  async def purchase(self, membership: Membership) -> Membership:
    purchased = await self.repository.add_if_no_active(membership)

    if purchased is None:
      raise ActiveMembershipExists

    return purchased

  async def get(self, membership_id: int) -> Membership | None:
    return await self.repository.get(membership_id)

  async def get_active(self, client_id: int, *, on: date) -> Membership | None:
    return await self.repository.get_active(client_id, on=on)

  async def consume_session(self, membership: Membership, *, on: date) -> None:
    membership.consume_session(on=on)

    if membership.remaining_sessions.value is not None:
      await self.repository.update_remaining_sessions(membership)
