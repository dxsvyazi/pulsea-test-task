from pulsea.domain.entities.membership import Membership
from pulsea.domain.value_objects.membership import RemainingSessions
from pulsea.infrastructure.models.membership import MembershipORM


def orm_to_domain(row: MembershipORM) -> Membership:
  return Membership(
    id=row.id,
    client_id=row.client_id,
    plan_id=row.plan_id,
    purchase_date=row.purchase_date,
    last_valid_date=row.last_valid_date,
    remaining_sessions=RemainingSessions(value=row.remaining_sessions),
  )


def domain_to_orm(membership: Membership, *, generate_id: bool = False) -> MembershipORM:
  return MembershipORM(
    id=None if generate_id else membership.id,
    client_id=membership.client_id,
    plan_id=membership.plan_id,
    purchase_date=membership.purchase_date,
    last_valid_date=membership.last_valid_date,
    remaining_sessions=membership.remaining_sessions.value,
  )
