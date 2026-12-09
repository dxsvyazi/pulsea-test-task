from dataclasses import dataclass

from pulsea.application.errors import ClientNotFound, PlanNotFound
from pulsea.application.ports.clock import IClock
from pulsea.application.ports.uow import IUnitOfWork
from pulsea.domain.entities.membership import Membership
from pulsea.domain.services.client import ClientService
from pulsea.domain.services.membership import MembershipService
from pulsea.domain.services.plan import PlanService


@dataclass(frozen=True, slots=True, kw_only=True)
class PurchaseMembershipCommand:
  client_id: int
  plan_id: int


@dataclass(frozen=True, slots=True)
class PurchaseMembership:
  uow: IUnitOfWork
  clients: ClientService
  plans: PlanService
  memberships: MembershipService
  clock: IClock

  async def execute(self, command: PurchaseMembershipCommand) -> Membership:
    async with self.uow.begin(write=True):
      if await self.clients.get(command.client_id) is None:
        raise ClientNotFound

      plan = await self.plans.get(command.plan_id)

      if plan is None:
        raise PlanNotFound

      membership = Membership.purchase(client_id=command.client_id, plan=plan, purchase_date=self.clock().date())

      return await self.memberships.purchase(membership)
