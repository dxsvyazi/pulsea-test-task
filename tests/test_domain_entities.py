from dataclasses import FrozenInstanceError, dataclass
from datetime import date, datetime, timedelta, timezone
from inspect import Parameter, signature
from typing import ClassVar

import pytest

from pulsea.domain.entities.base import BaseEntity
from pulsea.domain.entities.client import Client
from pulsea.domain.entities.membership import Membership
from pulsea.domain.entities.plan import Plan
from pulsea.domain.entities.visit import Visit
from pulsea.domain.exceptions.membership import NoActiveMembership
from pulsea.domain.validation import validate
from pulsea.domain.value_objects.base import IValueObject
from pulsea.domain.value_objects.client import ClientName, PhoneNumber
from pulsea.domain.value_objects.membership import RemainingSessions
from pulsea.domain.value_objects.plan import PlanDuration, PlanName, PlanPrice, SessionAllowance
from pulsea.shared.constraints import MAX_NAME_LEN, MAX_PLAN_DURATION_DAYS, MAX_PLAN_PRICE_RUBLES, MAX_SESSION_ALLOWANCE
from pulsea.shared.exceptions import ValidationException


def test_base_entity_identity_is_keyword_only() -> None:
  with pytest.raises(TypeError):
    BaseEntity(1)


def test_base_entity_applies_field_validator_results() -> None:
  @dataclass(frozen=True, kw_only=True)
  class LabeledEntity(BaseEntity[int]):
    label: str

    @validate("label")
    @classmethod
    def normalize_label(cls, value: str) -> str:
      return value.strip()

  assert LabeledEntity(id=1, label="  Member  ").label == "Member"


def test_base_entity_binds_inherited_field_validators_to_the_subclass() -> None:
  @dataclass(frozen=True, kw_only=True)
  class LabeledEntity(BaseEntity[int]):
    label: str
    prefix: ClassVar[str] = "base: "

    @validate("label")
    @classmethod
    def prefix_label(cls, value: str) -> str:
      return cls.prefix + value

  class SpecialEntity(LabeledEntity):
    prefix = "special: "

  assert LabeledEntity(id=1, label="Member").label == "base: Member"
  assert SpecialEntity(id=1, label="Member").label == "special: Member"


def test_base_entity_validates_inherited_value_object_fields() -> None:
  class PreferredClient(Client):
    pass

  with pytest.raises(ValidationException):
    PreferredClient(id=1, name="Anna", phone=PhoneNumber(value="+79991234567"))


def test_base_entity_wraps_raw_values_when_updating_value_object_fields() -> None:
  client = Client(id=1, name=ClientName(value="Anna"), phone=PhoneNumber(value="+79991234567"))

  client._set("name", "Maria")

  assert client.name == ClientName(value="Maria")


def test_base_entity_rejects_invalid_value_object_updates() -> None:
  name = ClientName(value="Anna")
  phone = PhoneNumber(value="+79991234567")
  client = Client(id=1, name=name, phone=phone)

  with pytest.raises(ValidationException):
    client._set("name", phone)
  with pytest.raises(ValidationException):
    client._set("name", "  ")

  assert client.name is name


def test_entities_are_frozen_and_keyword_only() -> None:
  client = Client(id=1, name=ClientName(value="Anna"), phone=PhoneNumber(value="+79991234567"))
  plan = Plan(
    id=1,
    name=PlanName(value="Разовое"),
    session_allowance=SessionAllowance(value=1),
    duration_days=PlanDuration(value=7),
    price_rubles=PlanPrice(value=1000),
  )
  membership = Membership.purchase(id=1, client_id=client.id, plan=plan, purchase_date=date(2026, 12, 9))
  visit = Visit(id=1, membership_id=membership.id, checked_in_at=datetime(2026, 12, 9, tzinfo=timezone.utc))

  for entity in (client, plan, membership, visit):
    assert all(parameter.kind is Parameter.KEYWORD_ONLY for parameter in signature(type(entity)).parameters.values())
    with pytest.raises(FrozenInstanceError):
      entity.id = 2


def test_visit_normalizes_check_in_to_utc() -> None:
  club_timezone = timezone(timedelta(hours=7))
  visit = Visit(membership_id=1, checked_in_at=datetime(2026, 12, 9, 2, tzinfo=club_timezone))

  assert visit.checked_in_at.isoformat() == "2026-12-08T19:00:00+00:00"


def test_visit_rejects_check_in_without_a_timezone() -> None:
  with pytest.raises(ValidationException):
    Visit(membership_id=1, checked_in_at=datetime(2026, 12, 9, 2))


@pytest.mark.parametrize(
  ("purchase_date", "last_valid_date"),
  [
    (datetime(2026, 12, 9, tzinfo=timezone.utc), date(2026, 12, 16)),
    (date(2026, 12, 9), datetime(2026, 12, 16, tzinfo=timezone.utc)),
  ],
)
def test_membership_requires_calendar_dates(purchase_date: date, last_valid_date: date) -> None:
  with pytest.raises(ValidationException):
    Membership(
      client_id=1,
      plan_id=1,
      purchase_date=purchase_date,
      last_valid_date=last_valid_date,
      remaining_sessions=RemainingSessions(value=1),
    )


def test_membership_purchase_requires_a_calendar_date() -> None:
  plan = Plan(
    id=1,
    name=PlanName(value="Разовое"),
    session_allowance=SessionAllowance(value=1),
    duration_days=PlanDuration(value=7),
    price_rubles=PlanPrice(value=1000),
  )

  with pytest.raises(ValidationException):
    Membership.purchase(client_id=1, plan=plan, purchase_date="2026-12-09")


def test_membership_eligibility_requires_a_calendar_date() -> None:
  membership = Membership(
    client_id=1,
    plan_id=1,
    purchase_date=date(2026, 12, 9),
    last_valid_date=date(2026, 12, 16),
    remaining_sessions=RemainingSessions(value=1),
  )

  with pytest.raises(ValidationException):
    membership.is_active(on=datetime(2026, 12, 9, tzinfo=timezone.utc))


@pytest.mark.parametrize(
  ("on", "active"),
  [
    (date(2026, 12, 8), False),
    (date(2026, 12, 9), True),
    (date(2026, 12, 16), True),
    (date(2026, 12, 17), False),
  ],
)
def test_membership_term_includes_purchase_day_and_last_valid_day(on: date, active: bool) -> None:
  plan = Plan(
    id=1,
    name=PlanName(value="Разовое"),
    session_allowance=SessionAllowance(value=1),
    duration_days=PlanDuration(value=7),
    price_rubles=PlanPrice(value=1000),
  )
  membership = Membership.purchase(id=1, client_id=2, plan=plan, purchase_date=date(2026, 12, 9))

  assert membership.last_valid_date == date(2026, 12, 16)
  assert membership.is_active(on=on) is active


def test_consuming_last_session_exhausts_the_existing_membership() -> None:
  plan = Plan(
    id=1,
    name=PlanName(value="Разовое"),
    session_allowance=SessionAllowance(value=1),
    duration_days=PlanDuration(value=7),
    price_rubles=PlanPrice(value=1000),
  )
  today = date(2026, 12, 9)
  membership = Membership.purchase(id=1, client_id=2, plan=plan, purchase_date=today)

  updated = membership.consume_session(on=today)

  assert updated is membership
  assert membership.remaining_sessions == RemainingSessions(value=0)
  assert not membership.is_active(on=today)
  with pytest.raises(NoActiveMembership):
    membership.consume_session(on=today)


def test_unlimited_membership_keeps_its_allowance_and_still_expires() -> None:
  plan = Plan(
    id=3,
    name=PlanName(value="Безлимит"),
    session_allowance=SessionAllowance(value=None),
    duration_days=PlanDuration(value=30),
    price_rubles=PlanPrice(value=9000),
  )
  membership = Membership.purchase(id=1, client_id=2, plan=plan, purchase_date=date(2026, 12, 9))
  balance = membership.remaining_sessions

  assert balance == RemainingSessions(value=None)
  assert membership.consume_session(on=date(2027, 1, 8)).remaining_sessions is balance
  with pytest.raises(NoActiveMembership):
    membership.consume_session(on=date(2027, 1, 9))


@pytest.mark.parametrize("name_type", [ClientName, PlanName])
@pytest.mark.parametrize("value", ["", "  ", " Anna ", "x" * (MAX_NAME_LEN + 1)])
def test_value_object_names_reject_blank_untrimmed_or_overlong_names(
  name_type: type[IValueObject[str]], value: str
) -> None:
  with pytest.raises(ValidationException):
    name_type(value=value)


@pytest.mark.parametrize(
  "value", ["79991234567", "+079991234567", "+7 9991234567", "+7９９９１２３４５６７", "+1", "+1234567890123456"]
)
def test_phone_number_rejects_noncanonical_values(value: str) -> None:
  with pytest.raises(ValidationException):
    PhoneNumber(value=value)


@pytest.mark.parametrize("value", [0, -1, True, 1.5, None, MAX_PLAN_DURATION_DAYS + 1])
def test_plan_duration_requires_whole_days_in_range(value: int | float | None) -> None:
  with pytest.raises(ValidationException):
    PlanDuration(value=value)


@pytest.mark.parametrize("value", [0, -1, True, 1.5, MAX_SESSION_ALLOWANCE + 1])
def test_limited_plan_allowance_requires_whole_sessions_in_range(value: int | float) -> None:
  with pytest.raises(ValidationException):
    SessionAllowance(value=value)


def test_exhausted_balance_cannot_be_used_as_a_plan_allowance() -> None:
  balance = RemainingSessions(value=0)

  with pytest.raises(ValidationException):
    Plan(
      id=1,
      name=PlanName(value="Разовое"),
      session_allowance=balance,
      duration_days=PlanDuration(value=7),
      price_rubles=PlanPrice(value=1000),
    )


def test_remaining_sessions_order_finite_balances_below_unlimited() -> None:
  exhausted = RemainingSessions(value=0)
  limited = RemainingSessions(value=1)
  unlimited = RemainingSessions(value=None)

  assert exhausted == 0
  assert hash(exhausted) == hash(0)
  assert not exhausted > 0
  assert exhausted <= 0 < limited < unlimited
  assert unlimited > MAX_SESSION_ALLOWANCE
  assert unlimited >= RemainingSessions(value=None)


def test_subtracting_sessions_returns_a_new_finite_balance() -> None:
  balance = RemainingSessions(value=2)

  assert balance - 1 == RemainingSessions(value=1)
  assert balance == 2


@pytest.mark.parametrize("amount", [-1, 3])
def test_subtracting_sessions_rejects_negative_amounts_and_overdraws(amount: int) -> None:
  balance = RemainingSessions(value=2)

  with pytest.raises(ValidationException):
    balance - amount


@pytest.mark.parametrize("value", [-1, True, 1.5, MAX_PLAN_PRICE_RUBLES + 1])
def test_plan_price_requires_whole_rubles_in_range(value: int | float) -> None:
  with pytest.raises(ValidationException):
    PlanPrice(value=value)


def test_static_validation_accepts_values_at_the_limits() -> None:
  ClientName.validate("x" * MAX_NAME_LEN)
  PlanName.validate("x" * MAX_NAME_LEN)
  PhoneNumber.validate("+123456789012345")
  PlanDuration.validate(MAX_PLAN_DURATION_DAYS)
  SessionAllowance.validate(MAX_SESSION_ALLOWANCE)
  PlanPrice.validate(0)
  PlanPrice.validate(MAX_PLAN_PRICE_RUBLES)
