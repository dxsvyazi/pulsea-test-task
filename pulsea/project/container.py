from collections.abc import AsyncIterator
from datetime import datetime
from functools import partial
from zoneinfo import ZoneInfo

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import AsyncAdaptedQueuePool
from wireup import AsyncContainer, create_async_container, injectable

from pulsea.application.ports.clock import IClock
from pulsea.application.ports.plans import IPlansProvider
from pulsea.application.ports.uow import IUnitOfWork
from pulsea.application.usecases.client import GetClient, GetClientByPhone, RegisterClient
from pulsea.application.usecases.membership import PurchaseMembership
from pulsea.application.usecases.plan import ListPlans, SeedPlans
from pulsea.application.usecases.visit import ListVisits, RecordVisit
from pulsea.domain.ports.repositories.client import IClientRepository
from pulsea.domain.ports.repositories.membership import IMembershipRepository
from pulsea.domain.ports.repositories.plan import IPlanRepository
from pulsea.domain.ports.repositories.visit import IVisitRepository
from pulsea.domain.services.client import ClientService
from pulsea.domain.services.membership import MembershipService
from pulsea.domain.services.plan import PlanService
from pulsea.domain.services.visit import VisitService
from pulsea.infrastructure.providers.plans import JsonPlansProvider
from pulsea.infrastructure.repositories.client import ClientRepository
from pulsea.infrastructure.repositories.membership import MembershipRepository
from pulsea.infrastructure.repositories.plan import PlanRepository
from pulsea.infrastructure.repositories.visit import VisitRepository
from pulsea.infrastructure.session_manager import SessionManager
from pulsea.infrastructure.uow import SqlAlchemyUnitOfWork
from pulsea.project.configs.database import DatabaseSettings
from pulsea.project.configs.service import ServiceSettings


@injectable(lifetime="singleton")
async def database_engine(settings: DatabaseSettings) -> AsyncIterator[AsyncEngine]:
  url = make_url(settings.pulsea_database_url.get_secret_value())
  in_memory = url.database in (None, "", ":memory:") or url.query.get("mode") == "memory"
  if url.get_backend_name() == "sqlite" and in_memory:
    # Each transaction needs exclusive use of the connection that holds the in-memory database.
    engine = create_async_engine(
      url, poolclass=AsyncAdaptedQueuePool, pool_size=1, max_overflow=0, pool_pre_ping=True, hide_parameters=True
    )
  else:
    engine = create_async_engine(url, pool_pre_ping=True, hide_parameters=True)

  try:
    yield engine
  finally:
    await engine.dispose()


@injectable(lifetime="singleton")
def database_session_maker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
  return async_sessionmaker(engine, expire_on_commit=False)


@injectable(lifetime="singleton")
def service_settings() -> ServiceSettings:
  return ServiceSettings()


@injectable(lifetime="singleton")
def club_clock() -> IClock:
  return partial(datetime.now, ZoneInfo("Europe/Moscow"))


_INJECTABLES = (
  service_settings,
  database_engine,
  database_session_maker,
  club_clock,
  injectable(SessionManager),
  injectable(SqlAlchemyUnitOfWork, as_type=IUnitOfWork),
  injectable(ClientRepository, as_type=IClientRepository),
  injectable(MembershipRepository, as_type=IMembershipRepository),
  injectable(PlanRepository, as_type=IPlanRepository),
  injectable(VisitRepository, as_type=IVisitRepository),
  injectable(JsonPlansProvider, as_type=IPlansProvider),
  injectable(ClientService),
  injectable(MembershipService),
  injectable(PlanService),
  injectable(VisitService),
  injectable(RegisterClient),
  injectable(GetClient),
  injectable(GetClientByPhone),
  injectable(PurchaseMembership),
  injectable(SeedPlans),
  injectable(ListPlans),
  injectable(RecordVisit),
  injectable(ListVisits),
)


def create_container(database_settings: DatabaseSettings | None = None) -> AsyncContainer:
  @injectable(lifetime="singleton")
  def db_settings() -> DatabaseSettings:
    return database_settings or DatabaseSettings()  # type: ignore

  return create_async_container(injectables=[db_settings, *_INJECTABLES])
