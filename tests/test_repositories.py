from collections.abc import AsyncIterator
from datetime import date, datetime, timedelta, timezone

import pytest
import pytest_asyncio
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from pulsea.domain.entities.client import Client
from pulsea.domain.entities.membership import Membership
from pulsea.domain.entities.plan import Plan
from pulsea.domain.entities.visit import Visit
from pulsea.domain.errors import DuplicatePhoneNumber
from pulsea.domain.value_objects.client import ClientName, PhoneNumber
from pulsea.domain.value_objects.plan import PlanDuration, PlanName, PlanPrice, SessionAllowance
from pulsea.infrastructure.models.base import BaseORM
from pulsea.infrastructure.models.membership import MembershipORM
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


def make_client(name: str, phone: str) -> Client:
  return Client(name=ClientName(value=name), phone=PhoneNumber(value=phone))


@pytest.mark.asyncio
async def test_client_phone_conflict_preserves_the_original_client(uow: SqlAlchemyUnitOfWork) -> None:
  clients = ClientRepository(uow.session_manager)
  new_client = make_client("Anna", "+79991234567")

  async with uow.begin():
    client = await clients.add(new_client)

  assert new_client.id is None
  assert client.id is not None and client.id > 0

  with pytest.raises(DuplicatePhoneNumber):
    async with uow.begin():
      await clients.add(make_client("Maria", "+79991234567"))

  async with uow.begin():
    assert await clients.get(client.id) == client
    assert await clients.get_by_phone(new_client.phone) == client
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
    client = await clients.add(make_client("Anna", "+79991234567"))
    assert client.id is not None
    await plans.seed([plan])
    purchase = Membership.purchase(client_id=client.id, plan=plan, purchase_date=purchase_date)
    membership = await memberships.add(purchase)

  assert purchase.id is None
  assert membership.id is not None and membership.id > 0

  async with uow.begin():
    assert await memberships.get_active(client.id, on=date(2026, 12, 8)) is None
    assert await memberships.get_active(client.id, on=date(2026, 12, 17)) is None
    assert await memberships.get_active(client.id + 1, on=last_valid_date) is None
    active = await memberships.get_active(client.id, on=last_valid_date)
    assert active is not None
    assert active.id == membership.id
    assert active.remaining_sessions.value == 1
    active.consume_session(on=last_valid_date)
    await memberships.update_remaining_sessions(active)

  async with uow.begin():
    assert await memberships.get_active(client.id, on=last_valid_date) is None


@pytest.mark.asyncio
async def test_active_lookup_loads_only_the_eligible_membership(uow: SqlAlchemyUnitOfWork) -> None:
  clients = ClientRepository(uow.session_manager)
  plans = PlanRepository(uow.session_manager)
  memberships = MembershipRepository(uow.session_manager)
  unlimited = make_plan(3, None)
  limited = make_plan(1, 1)
  today = date(2026, 12, 9)

  async with uow.begin():
    client = await clients.add(make_client("Anna", "+79991234567"))
    assert client.id is not None
    await plans.seed([limited, unlimited])
    eligible = await memberships.add(Membership.purchase(client_id=client.id, plan=unlimited, purchase_date=today))
    exhausted = Membership.purchase(client_id=client.id, plan=limited, purchase_date=today).consume_session(on=today)
    await memberships.add(exhausted)

  loaded_ids: list[int] = []

  def record_load(row: MembershipORM, _context: object) -> None:
    loaded_ids.append(row.id)

  event.listen(MembershipORM, "load", record_load)
  try:
    async with uow.begin():
      assert await memberships.get_active(client.id, on=today) == eligible
  finally:
    event.remove(MembershipORM, "load", record_load)

  assert loaded_ids == [eligible.id]


@pytest.mark.asyncio
async def test_visit_history_spans_client_memberships_in_utc_order(uow: SqlAlchemyUnitOfWork) -> None:
  clients = ClientRepository(uow.session_manager)
  plans = PlanRepository(uow.session_manager)
  memberships = MembershipRepository(uow.session_manager)
  visits = VisitRepository(uow.session_manager)
  plan = make_plan(3, None)
  local_timezone = timezone(timedelta(hours=7))

  async with uow.begin():
    client = await clients.add(make_client("Anna", "+79991234567"))
    other_client = await clients.add(make_client("Maria", "+79991234568"))
    assert client.id is not None and other_client.id is not None
    await plans.seed([plan])
    previous = await memberships.add(
      Membership.purchase(client_id=client.id, plan=plan, purchase_date=date(2026, 12, 1))
    )
    current = await memberships.add(
      Membership.purchase(client_id=client.id, plan=plan, purchase_date=date(2026, 12, 9))
    )
    other = await memberships.add(
      Membership.purchase(client_id=other_client.id, plan=plan, purchase_date=date(2026, 12, 9))
    )
    assert previous.id is not None and current.id is not None and other.id is not None
    newest = await visits.add(
      Visit(membership_id=current.id, checked_in_at=datetime(2026, 12, 9, 8, tzinfo=timezone.utc))
    )
    local_visit = Visit(membership_id=current.id, checked_in_at=datetime(2026, 12, 9, 14, tzinfo=local_timezone))
    earlier = await visits.add(local_visit)
    oldest = await visits.add(
      Visit(membership_id=previous.id, checked_in_at=datetime(2026, 12, 8, tzinfo=timezone.utc))
    )
    same_time = await visits.add(Visit(membership_id=current.id, checked_in_at=newest.checked_in_at))
    await visits.add(Visit(membership_id=other.id, checked_in_at=newest.checked_in_at))

  assert local_visit.id is None
  assert earlier.id is not None and earlier.id > 0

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
    client = await clients.add(make_client("Anna", "+79991234567"))
    assert client.id is not None
    await plans.seed([plan])
    await memberships.add(Membership.purchase(client_id=client.id, plan=plan, purchase_date=today))

  with pytest.raises(RuntimeError, match="cancel check-in"):
    async with uow.begin():
      active = await memberships.get_active(client.id, on=today)
      assert active is not None and active.id is not None
      active.consume_session(on=today)
      await memberships.update_remaining_sessions(active)
      await visits.add(Visit(membership_id=active.id, checked_in_at=check_in))
      raise RuntimeError("cancel check-in")

  async with uow.begin():
    active = await memberships.get_active(client.id, on=today)
    assert active is not None and active.remaining_sessions.value == 1
    assert await visits.list_for_client(client.id) == []
