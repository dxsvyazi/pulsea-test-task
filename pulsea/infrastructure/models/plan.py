from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from pulsea.infrastructure.models.base import BaseORM
from pulsea.shared.constraints import (
  MAX_NAME_LEN,
  MAX_PLAN_DURATION_DAYS,
  MAX_PLAN_PRICE_RUBLES,
  MAX_SESSION_ALLOWANCE,
  MIN_PLAN_DURATION_DAYS,
  MIN_PLAN_PRICE_RUBLES,
  MIN_SESSION_ALLOWANCE,
)


class PlanORM(BaseORM):
  __tablename__ = "plans"
  __table_args__ = (
    CheckConstraint(f"name = trim(name) AND length(name) BETWEEN 1 AND {MAX_NAME_LEN}", name="name"),
    CheckConstraint(
      f"session_allowance BETWEEN {MIN_SESSION_ALLOWANCE} AND {MAX_SESSION_ALLOWANCE} "
      "AND session_allowance = CAST(session_allowance AS INTEGER)",
      name="session_allowance",
    ),
    CheckConstraint(
      f"duration_days BETWEEN {MIN_PLAN_DURATION_DAYS} AND {MAX_PLAN_DURATION_DAYS} "
      "AND duration_days = CAST(duration_days AS INTEGER)",
      name="duration_days",
    ),
    CheckConstraint(
      f"price_rubles BETWEEN {MIN_PLAN_PRICE_RUBLES} AND {MAX_PLAN_PRICE_RUBLES} "
      "AND price_rubles = CAST(price_rubles AS INTEGER)",
      name="price_rubles",
    ),
  )

  name: Mapped[str] = mapped_column(String(MAX_NAME_LEN))
  session_allowance: Mapped[int | None]
  duration_days: Mapped[int]
  price_rubles: Mapped[int]
