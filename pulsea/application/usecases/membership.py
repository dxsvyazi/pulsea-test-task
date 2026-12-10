from dataclasses import dataclass

from pulsea.application.commands.membership import PurchaseMembershipCommand
from pulsea.application.ports.clock import IClock
from pulsea.application.ports.uow import IUnitOfWork
from pulsea.domain.entities.membership import Membership
from pulsea.domain.services.client import ClientService
from pulsea.domain.services.membership import MembershipService
from pulsea.domain.services.plan import PlanService


@dataclass(frozen=True, slots=True)
class PurchaseMembership:
  uow: IUnitOfWork
  clients: ClientService
  plans: PlanService
  memberships: MembershipService
  clock: IClock

  async def execute(self, command: PurchaseMembershipCommand) -> Membership:
    async with self.uow.begin():
      await self.clients.get(command.client_id)

      plan = await self.plans.get(command.plan_id)

    # Start with the insert so SQLite can acquire the write lock without upgrading a read snapshot.
    async with self.uow.begin():
      membership = Membership.purchase(client_id=command.client_id, plan=plan, purchase_date=self.clock().date())

      return await self.memberships.purchase(membership)
