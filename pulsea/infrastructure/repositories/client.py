from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from pulsea.domain.entities.client import Client
from pulsea.domain.errors import DuplicatePhoneNumber
from pulsea.domain.repositories import IClientRepository
from pulsea.domain.value_objects.client import ClientName, PhoneNumber
from pulsea.infrastructure.mappers.client import domain_to_orm, orm_to_domain
from pulsea.infrastructure.models.client import ClientORM
from pulsea.infrastructure.repositories.base import SessionRepository


class ClientRepository(SessionRepository, IClientRepository):
  async def add(self, *, name: ClientName, phone: PhoneNumber) -> Client:
    client = Client(id=0, name=name, phone=phone)
    values = domain_to_orm(client, generate_id=True).dump()
    statement = (
      insert(ClientORM).values(values).on_conflict_do_nothing(index_elements=[ClientORM.phone]).returning(ClientORM)
    )
    result = await self.session.scalars(statement)
    if (row := result.one_or_none()) is None:
      raise DuplicatePhoneNumber
    return orm_to_domain(row)

  async def get(self, client_id: int) -> Client | None:
    row = await self.session.get(ClientORM, client_id)
    return orm_to_domain(row) if row is not None else None

  async def get_by_phone(self, phone: PhoneNumber) -> Client | None:
    result = await self.session.scalars(select(ClientORM).where(ClientORM.phone == phone.value))
    row = result.one_or_none()
    return orm_to_domain(row) if row is not None else None
