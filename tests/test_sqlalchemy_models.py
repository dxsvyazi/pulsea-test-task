from collections.abc import Iterator
from datetime import date, datetime

import pytest
from sqlalchemy import Connection, create_engine
from sqlalchemy.exc import IntegrityError

from pulsea.infrastructure.models.base import BaseORM


@pytest.fixture
def database() -> Iterator[Connection]:
  engine = create_engine("sqlite://")
  try:
    with engine.begin() as connection:
      connection.exec_driver_sql("PRAGMA foreign_keys=ON")
      BaseORM.metadata.create_all(connection)
      yield connection
  finally:
    engine.dispose()


def test_sqlite_generates_ids_and_accepts_a_fixed_unlimited_plan_id(database: Connection) -> None:
  clients = BaseORM.metadata.tables["clients"]
  plans = BaseORM.metadata.tables["plans"]
  memberships = BaseORM.metadata.tables["memberships"]
  visits = BaseORM.metadata.tables["visits"]
  client_id = database.execute(clients.insert().values(name="Anna", phone="+79991234567")).inserted_primary_key[0]
  database.execute(plans.insert().values(id=3, name="Безлимит", duration_days=30, price_rubles=9000))
  membership_id = database.execute(
    memberships.insert().values(
      client_id=client_id, plan_id=3, purchase_date=date(2026, 12, 9), last_valid_date=date(2027, 1, 8)
    )
  ).inserted_primary_key[0]
  visit_id = database.execute(
    visits.insert().values(membership_id=membership_id, checked_in_at=datetime(2026, 12, 9, 12))
  ).inserted_primary_key[0]

  assert all(isinstance(id_, int) for id_ in (client_id, membership_id, visit_id))
  assert database.execute(plans.select()).one().session_allowance is None
  assert database.execute(memberships.select()).one().remaining_sessions is None
  assert database.execute(visits.select()).one().membership_id == membership_id


@pytest.mark.parametrize("phone", ["+79991234567", "+012", "+1", "+1234567890123456", "+7９９"])
def test_sqlite_rejects_duplicate_and_invalid_phone_numbers(database: Connection, phone: str) -> None:
  clients = BaseORM.metadata.tables["clients"]
  database.execute(clients.insert().values(name="Anna", phone="+79991234567"))

  with pytest.raises(IntegrityError):
    database.execute(clients.insert().values(name="Maria", phone=phone))


@pytest.mark.parametrize(
  ("field", "invalid"),
  [("name", ""), ("name", "x" * 251), ("session_allowance", 0), ("duration_days", 367), ("price_rubles", 1.5)],
)
def test_sqlite_rejects_invalid_plan_terms(database: Connection, field: str, invalid: str | int | float) -> None:
  plans = BaseORM.metadata.tables["plans"]
  values = {"name": "Разовое", "duration_days": 7, "session_allowance": 1, "price_rubles": 1000, field: invalid}

  with pytest.raises(IntegrityError):
    database.execute(plans.insert().values(values))


@pytest.mark.parametrize(
  ("field", "invalid"), [("client_id", 2), ("remaining_sessions", -1), ("last_valid_date", date(2026, 12, 8))]
)
def test_sqlite_enforces_membership_constraints(database: Connection, field: str, invalid: int | date) -> None:
  clients = BaseORM.metadata.tables["clients"]
  plans = BaseORM.metadata.tables["plans"]
  memberships = BaseORM.metadata.tables["memberships"]
  database.execute(clients.insert().values(id=1, name="Anna", phone="+79991234567"))
  database.execute(plans.insert().values(id=1, name="Разовое", duration_days=7, session_allowance=1, price_rubles=1000))
  values = {
    "client_id": 1,
    "plan_id": 1,
    "purchase_date": date(2026, 12, 9),
    "last_valid_date": date(2026, 12, 16),
    "remaining_sessions": 0,
    field: invalid,
  }

  with pytest.raises(IntegrityError):
    database.execute(memberships.insert().values(values))
