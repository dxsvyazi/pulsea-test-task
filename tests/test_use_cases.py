import json
from asyncio import gather
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from pydantic import ValidationError
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from pulsea.application.commands.client import RegisterClientCommand
from pulsea.application.commands.membership import PurchaseMembershipCommand
from pulsea.application.usecases.client import GetClient, RegisterClient
from pulsea.application.usecases.membership import PurchaseMembership
from pulsea.application.usecases.plan import ListPlans, SeedPlans
from pulsea.application.usecases.visit import ListVisits, RecordVisit
from pulsea.domain.entities.membership import Membership
from pulsea.domain.exceptions.client import ClientNotFound, DuplicatePhoneNumber
from pulsea.domain.exceptions.membership import ActiveMembershipExists, NoActiveMembership
from pulsea.domain.exceptions.plan import PlanNotFound
from pulsea.domain.ports.repositories.client import IClientRepository
from pulsea.domain.ports.repositories.plan import IPlanRepository
from pulsea.domain.services.client import ClientService
from pulsea.domain.services.membership import MembershipService
from pulsea.domain.services.plan import PlanService
from pulsea.domain.services.visit import VisitService
from pulsea.infrastructure.models.base import BaseORM
from pulsea.infrastructure.providers.plans import JsonPlansProvider
from pulsea.infrastructure.repositories.client import ClientRepository
from pulsea.infrastructure.repositories.membership import MembershipRepository
from pulsea.infrastructure.repositories.plan import PlanRepository
from pulsea.infrastructure.repositories.visit import VisitRepository
from pulsea.infrastructure.session_manager import SessionManager
from pulsea.infrastructure.uow import SqlAlchemyUnitOfWork
from pulsea.project.configs.service import ServiceSettings


@dataclass
class FixedClock:
  now: datetime = datetime(2026, 12, 9, 0, 30, tzinfo=timezone(timedelta(hours=7)))

  def __call__(self) -> datetime:
    return self.now


@pytest_asyncio.fixture(loop_scope="function")
async def uow(tmp_path: Path) -> AsyncIterator[SqlAlchemyUnitOfWork]:
  engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'pulsea.sqlite'}")
  try:
    async with engine.begin() as connection:
      await connection.run_sync(BaseORM.metadata.create_all)
    yield SqlAlchemyUnitOfWork(SessionManager(async_sessionmaker(engine)))
  finally:
    await engine.dispose()


@pytest.fixture
def clock() -> FixedClock:
  return FixedClock()


@pytest.fixture
def default_plans_provider(monkeypatch: pytest.MonkeyPatch) -> JsonPlansProvider:
  monkeypatch.delenv("SERVICE_PLANS_CONFIG_JSON", raising=False)
  return JsonPlansProvider(ServiceSettings())


@pytest_asyncio.fixture(loop_scope="function")
async def client_id(uow: SqlAlchemyUnitOfWork, default_plans_provider: JsonPlansProvider) -> int:
  await SeedPlans(uow, PlanService(PlanRepository(uow.session_manager)), default_plans_provider).execute()
  register_client = RegisterClient(uow, ClientService(ClientRepository(uow.session_manager)))
  client = await register_client.execute(RegisterClientCommand(name="Anna", phone="+79991234567"))
  assert client.id is not None
  return client.id


def purchase_membership(uow: SqlAlchemyUnitOfWork, clock: FixedClock) -> PurchaseMembership:
  return PurchaseMembership(
    uow,
    ClientService(ClientRepository(uow.session_manager)),
    PlanService(PlanRepository(uow.session_manager)),
    MembershipService(MembershipRepository(uow.session_manager)),
    clock,
  )


@pytest.mark.asyncio
async def test_lookup_services_raise_for_missing_entities() -> None:
  client_repository = AsyncMock(spec=IClientRepository)
  client_repository.get.return_value = None
  plan_repository = AsyncMock(spec=IPlanRepository)
  plan_repository.get.return_value = None

  with pytest.raises(ClientNotFound):
    await ClientService(client_repository).get(1)
  with pytest.raises(PlanNotFound):
    await PlanService(plan_repository).get(1)


@pytest.mark.asyncio
async def test_registered_client_can_be_loaded_and_duplicate_preserves_original(uow: SqlAlchemyUnitOfWork) -> None:
  clients = ClientService(ClientRepository(uow.session_manager))
  register_client = RegisterClient(uow, clients)
  get_client = GetClient(uow, clients, MembershipService(MembershipRepository(uow.session_manager)), FixedClock())
  client = await register_client.execute(RegisterClientCommand(name="Anna", phone="+79991234567"))
  assert client.id is not None

  with pytest.raises(DuplicatePhoneNumber):
    await register_client.execute(RegisterClientCommand(name="Maria", phone="+79991234567"))

  details = await get_client.execute(client.id)
  assert details.client.name.value == "Anna"
  assert details.active_membership is None
  with pytest.raises(ClientNotFound):
    await get_client.execute(client.id + 1)


@pytest.mark.asyncio
async def test_plans_are_seeded_with_fixed_terms(
  uow: SqlAlchemyUnitOfWork, default_plans_provider: JsonPlansProvider
) -> None:
  plans = PlanService(PlanRepository(uow.session_manager))
  seed_plans = SeedPlans(uow, plans, default_plans_provider)
  await seed_plans.execute()
  await seed_plans.execute()

  assert [
    (plan.id, plan.name.value, plan.session_allowance.value, plan.duration_days.value, plan.price_rubles.value)
    for plan in await ListPlans(uow, plans).execute()
  ] == [(1, "Разовое", 1, 7, 1000), (2, "8 занятий", 8, 30, 6000), (3, "Безлимит", None, 30, 9000)]


@pytest.mark.asyncio
async def test_seed_plans_uses_configured_json_file(
  uow: SqlAlchemyUnitOfWork, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
  path = tmp_path / "club-plans.json"
  path.write_text(
    json.dumps([{"id": 12, "name": "Тестовый", "session_allowance": None, "duration_days": 60, "price_rubles": 2500}]),
    encoding="utf-8",
  )
  monkeypatch.setenv("SERVICE_PLANS_CONFIG_JSON", str(path))
  plans = PlanService(PlanRepository(uow.session_manager))

  await SeedPlans(uow, plans, JsonPlansProvider(ServiceSettings())).execute()

  [plan] = await ListPlans(uow, plans).execute()
  assert plan.id == 12
  assert plan.name.value == "Тестовый"
  assert plan.session_allowance.value is None
  assert plan.duration_days.value == 60
  assert plan.price_rubles.value == 2500


@pytest.mark.parametrize(
  "contents",
  [
    "[",
    '[{"id": "1", "name": "Test", "session_allowance": 1, "duration_days": 7, "price_rubles": 1000}]',
  ],
)
def test_json_plans_provider_rejects_malformed_input(tmp_path: Path, contents: str) -> None:
  path = tmp_path / "invalid.json"
  path.write_text(contents, encoding="utf-8")

  with pytest.raises(ValidationError):
    JsonPlansProvider(ServiceSettings(plans_config_json=path))()


@pytest.mark.asyncio
async def test_purchase_uses_club_date_and_preserves_inclusive_expiry(
  uow: SqlAlchemyUnitOfWork, client_id: int, clock: FixedClock
) -> None:
  purchase = purchase_membership(uow, clock)
  command = PurchaseMembershipCommand(client_id=client_id, plan_id=1)
  get_client = GetClient(
    uow,
    ClientService(ClientRepository(uow.session_manager)),
    MembershipService(MembershipRepository(uow.session_manager)),
    clock,
  )
  with pytest.raises(ClientNotFound):
    await purchase.execute(PurchaseMembershipCommand(client_id=client_id + 1, plan_id=1))
  with pytest.raises(PlanNotFound):
    await purchase.execute(PurchaseMembershipCommand(client_id=client_id, plan_id=99))

  original = await purchase.execute(command)
  assert original.purchase_date.isoformat() == "2026-12-09"
  assert original.last_valid_date.isoformat() == "2026-12-16"

  clock.now += timedelta(days=7)
  assert (await get_client.execute(client_id)).active_membership == original
  with pytest.raises(ActiveMembershipExists):
    await purchase.execute(command)

  clock.now += timedelta(days=1)
  assert (await get_client.execute(client_id)).active_membership is None
  assert (await purchase.execute(command)).id != original.id


@pytest.mark.asyncio
async def test_competing_purchases_leave_one_active_membership(
  uow: SqlAlchemyUnitOfWork, client_id: int, clock: FixedClock
) -> None:
  purchase = purchase_membership(uow, clock)
  command = PurchaseMembershipCommand(client_id=client_id, plan_id=1)

  results = await gather(purchase.execute(command), purchase.execute(command), return_exceptions=True)

  assert sum(isinstance(result, Membership) for result in results) == 1
  assert sum(isinstance(result, ActiveMembershipExists) for result in results) == 1


@pytest.mark.asyncio
async def test_competing_visits_consume_the_final_session_once_and_history_spans_renewals(
  uow: SqlAlchemyUnitOfWork, client_id: int, clock: FixedClock
) -> None:
  visits = VisitService(VisitRepository(uow.session_manager))
  record_visit = RecordVisit(uow, MembershipService(MembershipRepository(uow.session_manager)), visits, clock)
  list_visits = ListVisits(uow, visits)
  purchase = purchase_membership(uow, clock)
  limited = await purchase.execute(PurchaseMembershipCommand(client_id=client_id, plan_id=1))

  results = await gather(record_visit.execute(client_id), record_visit.execute(client_id), return_exceptions=True)
  assert results.count(0) == 1
  assert sum(isinstance(result, NoActiveMembership) for result in results) == 1
  with pytest.raises(NoActiveMembership):
    await record_visit.execute(client_id)

  unlimited = await purchase.execute(PurchaseMembershipCommand(client_id=client_id, plan_id=3))
  for _ in range(2):
    clock.now += timedelta(hours=1)
    assert await record_visit.execute(client_id) is None

  history = await list_visits.execute(client_id)
  assert [visit.membership_id for visit in history] == [unlimited.id, unlimited.id, limited.id]
  assert [visit.checked_in_at.isoformat() for visit in history] == [
    "2026-12-08T19:30:00+00:00",
    "2026-12-08T18:30:00+00:00",
    "2026-12-08T17:30:00+00:00",
  ]
  assert await list_visits.execute(client_id + 1) == []


@pytest.mark.asyncio
async def test_check_in_starts_with_a_conditional_write(
  uow: SqlAlchemyUnitOfWork, client_id: int, clock: FixedClock
) -> None:
  await purchase_membership(uow, clock).execute(PurchaseMembershipCommand(client_id=client_id, plan_id=1))
  visits = VisitService(VisitRepository(uow.session_manager))
  record_visit = RecordVisit(uow, MembershipService(MembershipRepository(uow.session_manager)), visits, clock)

  engine = uow.session_manager.session_maker.kw["bind"]
  assert isinstance(engine, AsyncEngine)
  statements: list[str] = []

  @event.listens_for(engine.sync_engine, "before_cursor_execute")
  def capture_statement(
    _connection: object,
    _cursor: object,
    statement: str,
    _parameters: object,
    _context: object,
    _executemany: bool,
  ) -> None:
    statements.append(" ".join(statement.upper().split()))

  assert await record_visit.execute(client_id) == 0
  assert statements[0].startswith("INSERT INTO VISITS ")
  assert "SELECT " in statements[0]


@pytest.mark.asyncio
async def test_failed_check_in_rolls_back_both_changes(
  uow: SqlAlchemyUnitOfWork, client_id: int, clock: FixedClock
) -> None:
  repository = VisitRepository(uow.session_manager)

  class FailingMembershipService(MembershipService):
    async def consume_session(self, membership: Membership, *, on: date) -> None:
      await super().consume_session(membership, on=on)
      await uow.session_manager.get_session().flush()
      [visit] = await repository.list_for_client(client_id)
      assert visit.membership_id == membership.id
      raise RuntimeError("check-in cancelled after decrement")

  membership_repository = MembershipRepository(uow.session_manager)
  visits = VisitService(repository)
  await purchase_membership(uow, clock).execute(PurchaseMembershipCommand(client_id=client_id, plan_id=1))

  failed_record = RecordVisit(uow, FailingMembershipService(membership_repository), visits, clock)
  with pytest.raises(RuntimeError, match="check-in cancelled after decrement"):
    await failed_record.execute(client_id)

  assert await ListVisits(uow, visits).execute(client_id) == []
  memberships = MembershipService(membership_repository)
  assert await RecordVisit(uow, memberships, visits, clock).execute(client_id) == 0
