from collections.abc import AsyncIterator
from datetime import date, datetime, timedelta, timezone

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from pulsea.domain.entities.membership import Membership
from pulsea.domain.entities.plan import Plan
from pulsea.domain.errors import DuplicatePhoneNumber
from pulsea.domain.value_objects.client import ClientName, PhoneNumber
from pulsea.domain.value_objects.plan import PlanDuration, PlanName, PlanPrice, SessionAllowance
from pulsea.infrastructure.models.base import BaseORM
from pulsea.infrastructure.repositories.client import ClientRepository
from pulsea.infrastructure.repositories.membership import MembershipRepository
from pulsea.infrastructure.repositories.plan import PlanRepository
from pulsea.infrastructure.repositories.visit import VisitRepository
from pulsea.infrastructure.session_manager import SessionManager
from pulsea.infrastructure.uow import SqlAlchemyUnitOfWork


@pytest_asyncio.fixture(loop_scope="function")
async def uow() -> AsyncIterator[SqlAlchemyUnitOfWork]:
  engine = create_async_engine("sqlite+aiosqlite://")
  try:
    async with engine.begin() as connection:
      await connection.exec_driver_sql("PRAGMA foreign_keys=ON")
      await connection.run_sync(BaseORM.metadata.create_all)
    yield SqlAlchemyUnitOfWork(SessionManager(async_sessionmaker(engine)))
  finally:
    await engine.dispose()


def make_plan(id: int, sessions: int | None, *, price: int = 1000) -> Plan:
  return Plan(
    id=id,
    name=PlanName(value="План"),
    session_allowance=SessionAllowance(value=sessions),
    duration_days=PlanDuration(value=7),
    price_rubles=PlanPrice(value=price),
  )


@pytest.mark.asyncio
async def test_client_phone_conflict_preserves_the_original_client(uow: SqlAlchemyUnitOfWork) -> None:
  clients = ClientRepository(uow.session_manager)
  phone = PhoneNumber(value="+79991234567")

  async with uow.begin():
    client = await clients.add(name=ClientName(value="Anna"), phone=phone)

  with pytest.raises(DuplicatePhoneNumber):
    async with uow.begin():
      await clients.add(name=ClientName(value="Maria"), phone=phone)

  async with uow.begin():
    assert await clients.get(client.id) == client
    assert await clients.get_by_phone(phone) == client
    assert await clients.get(client.id + 1) is None
    assert await clients.get_by_phone(PhoneNumber(value="+79991234568")) is None


@pytest.mark.asyncio
async def test_plan_seeding_preserves_existing_terms_and_lists_stable_ids(uow: SqlAlchemyUnitOfWork) -> None:
  plans = PlanRepository(uow.session_manager)
  limited = make_plan(1, 1)
  unlimited = make_plan(3, None)

  async with uow.begin():
    await plans.seed([unlimited, limited])
  async with uow.begin():
    await plans.seed([make_plan(3, None, price=9000), limited])

  async with uow.begin():
    assert await plans.get(3) == unlimited
    assert await plans.get(2) is None
    assert await plans.list_all() == [limited, unlimited]


@pytest.mark.asyncio
async def test_membership_lookup_respects_dates_and_persisted_session_balance(uow: SqlAlchemyUnitOfWork) -> None:
  clients = ClientRepository(uow.session_manager)
  plans = PlanRepository(uow.session_manager)
  memberships = MembershipRepository(uow.session_manager)
  plan = make_plan(1, 1)
  purchase_date = date(2026, 12, 9)
  last_valid_date = date(2026, 12, 16)

  async with uow.begin():
    client = await clients.add(name=ClientName(value="Anna"), phone=PhoneNumber(value="+79991234567"))
    await plans.seed([plan])
    membership = await memberships.add(
      Membership.purchase(id=0, client_id=client.id, plan=plan, purchase_date=purchase_date)
    )

  async with uow.begin():
    assert await memberships.get_active(client.id, on=date(2026, 12, 8)) is None
    assert await memberships.get_active(client.id, on=date(2026, 12, 17)) is None
    assert await memberships.get_active(client.id + 1, on=last_valid_date) is None
    active = await memberships.get_active(client.id, on=last_valid_date)
    assert active is not None
    assert active.id == membership.id > 0
    assert active.remaining_sessions.value == 1
    active.consume_session(on=last_valid_date)
    await memberships.update_remaining_sessions(active)

  async with uow.begin():
    assert await memberships.get_active(client.id, on=last_valid_date) is None


@pytest.mark.asyncio
async def test_visit_history_spans_client_memberships_in_utc_order(uow: SqlAlchemyUnitOfWork) -> None:
  clients = ClientRepository(uow.session_manager)
  plans = PlanRepository(uow.session_manager)
  memberships = MembershipRepository(uow.session_manager)
  visits = VisitRepository(uow.session_manager)
  plan = make_plan(3, None)
  local_timezone = timezone(timedelta(hours=7))

  async with uow.begin():
    client = await clients.add(name=ClientName(value="Anna"), phone=PhoneNumber(value="+79991234567"))
    other_client = await clients.add(name=ClientName(value="Maria"), phone=PhoneNumber(value="+79991234568"))
    await plans.seed([plan])
    previous = await memberships.add(
      Membership.purchase(id=0, client_id=client.id, plan=plan, purchase_date=date(2026, 12, 1))
    )
    current = await memberships.add(
      Membership.purchase(id=0, client_id=client.id, plan=plan, purchase_date=date(2026, 12, 9))
    )
    other = await memberships.add(
      Membership.purchase(id=0, client_id=other_client.id, plan=plan, purchase_date=date(2026, 12, 9))
    )
    newest = await visits.add(membership_id=current.id, checked_in_at=datetime(2026, 12, 9, 8, tzinfo=timezone.utc))
    earlier = await visits.add(membership_id=current.id, checked_in_at=datetime(2026, 12, 9, 14, tzinfo=local_timezone))
    oldest = await visits.add(membership_id=previous.id, checked_in_at=datetime(2026, 12, 8, tzinfo=timezone.utc))
    same_time = await visits.add(membership_id=current.id, checked_in_at=newest.checked_in_at)
    await visits.add(membership_id=other.id, checked_in_at=newest.checked_in_at)

  async with uow.begin():
    assert await visits.list_for_client(client.id) == [same_time, newest, earlier, oldest]
    assert earlier.checked_in_at.isoformat() == "2026-12-09T07:00:00+00:00"
    active = await memberships.get_active(client.id, on=date(2026, 12, 9))
    assert active is not None and active.remaining_sessions.value is None


@pytest.mark.asyncio
async def test_rolling_back_a_check_in_restores_the_session_and_removes_the_visit(uow: SqlAlchemyUnitOfWork) -> None:
  clients = ClientRepository(uow.session_manager)
  plans = PlanRepository(uow.session_manager)
  memberships = MembershipRepository(uow.session_manager)
  visits = VisitRepository(uow.session_manager)
  plan = make_plan(1, 1)
  check_in = datetime(2026, 12, 9, tzinfo=timezone.utc)
  today = check_in.date()

  async with uow.begin():
    client = await clients.add(name=ClientName(value="Anna"), phone=PhoneNumber(value="+79991234567"))
    await plans.seed([plan])
    await memberships.add(Membership.purchase(id=0, client_id=client.id, plan=plan, purchase_date=today))

  with pytest.raises(RuntimeError, match="cancel check-in"):
    async with uow.begin():
      active = await memberships.get_active(client.id, on=today)
      assert active is not None
      active.consume_session(on=today)
      await memberships.update_remaining_sessions(active)
      await visits.add(membership_id=active.id, checked_in_at=check_in)
      raise RuntimeError("cancel check-in")

  async with uow.begin():
    active = await memberships.get_active(client.id, on=today)
    assert active is not None and active.remaining_sessions.value == 1
    assert await visits.list_for_client(client.id) == []
