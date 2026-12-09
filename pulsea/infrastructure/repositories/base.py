from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from pulsea.infrastructure.session_manager import SessionManager


@dataclass(slots=True)
class SessionRepository:
  session_manager: SessionManager

  @property
  def session(self) -> AsyncSession:
    return self.session_manager.get_session()
