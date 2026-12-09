from pulsea.domain.entities.client import Client
from pulsea.domain.value_objects.client import ClientName, PhoneNumber
from pulsea.infrastructure.models.client import ClientORM


def orm_to_domain(row: ClientORM) -> Client:
  return Client(id=row.id, name=ClientName(value=row.name), phone=PhoneNumber(value=row.phone))


def domain_to_orm(client: Client, *, generate_id: bool = False) -> ClientORM:
  return ClientORM(id=None if generate_id else client.id, name=client.name.value, phone=client.phone.value)
