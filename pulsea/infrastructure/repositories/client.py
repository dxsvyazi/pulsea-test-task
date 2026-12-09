from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from pulsea.domain.entities.client import Client
from pulsea.domain.errors import DuplicatePhoneNumber
from pulsea.domain.repositories import IClientRepository
from pulsea.domain.value_objects.client import ClientName, PhoneNumber
from pulsea.infrastructure.models.client import ClientORM
from pulsea.infrastructure.repositories.base import SessionRepository


def _to_domain(row: ClientORM) -> Client:
  return Client(id=row.id, name=ClientName(value=row.name), phone=PhoneNumber(value=row.phone))


class ClientRepository(SessionRepository, IClientRepository):
  async def add(self, *, name: ClientName, phone: PhoneNumber) -> Client:
    statement = (
      insert(ClientORM)
      .values(name=name.value, phone=phone.value)
      .on_conflict_do_nothing(index_elements=[ClientORM.phone])
      .returning(ClientORM)
    )
    result = await self.session.scalars(statement)
    if (row := result.one_or_none()) is None:
      raise DuplicatePhoneNumber
    return _to_domain(row)

  async def get(self, client_id: int) -> Client | None:
    row = await self.session.get(ClientORM, client_id)
    return _to_domain(row) if row is not None else None

  async def get_by_phone(self, phone: PhoneNumber) -> Client | None:
    result = await self.session.scalars(select(ClientORM).where(ClientORM.phone == phone.value))
    row = result.one_or_none()
    return _to_domain(row) if row is not None else None
