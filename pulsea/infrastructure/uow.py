from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from pulsea.application.ports.uow import IUnitOfWork
from pulsea.infrastructure.session_manager import SessionManager


@dataclass(slots=True, frozen=True)
class SqlAlchemyUnitOfWork(IUnitOfWork):
  session_manager: SessionManager

  @asynccontextmanager
  async def begin(self, *, write: bool = False) -> AsyncGenerator[None]:
    async with self.session_manager.begin(write=write):
      yield
