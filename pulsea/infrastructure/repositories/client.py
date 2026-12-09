from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from pulsea.domain.entities.client import Client
from pulsea.domain.errors import DuplicatePhoneNumber
from pulsea.domain.ports.repositories.client import IClientRepository
from pulsea.domain.value_objects.client import PhoneNumber
from pulsea.infrastructure.mappers.client import domain_to_orm, orm_to_domain
from pulsea.infrastructure.models.client import ClientORM
from pulsea.infrastructure.repositories.base import SessionRepository


class ClientRepository(SessionRepository, IClientRepository):
  async def add(self, client: Client) -> Client:
    stmt = (
      insert(ClientORM)
      .values(domain_to_orm(client, generate_id=True).dump())
      .on_conflict_do_nothing(index_elements=[ClientORM.phone])
      .returning(ClientORM)
    )

    if (row := await self.session.scalar(stmt)) is None:
      raise DuplicatePhoneNumber

    return orm_to_domain(row)

  async def get(self, client_id: int) -> Client | None:
    row = await self.session.get(ClientORM, client_id)

    return row and orm_to_domain(row)

  async def get_by_phone(self, phone: PhoneNumber) -> Client | None:
    row = await self.session.scalar(select(ClientORM).where(ClientORM.phone == phone.value))

    return row and orm_to_domain(row)
