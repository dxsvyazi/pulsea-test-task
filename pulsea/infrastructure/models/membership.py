from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from pulsea.infrastructure.models.base import BaseORM
from pulsea.shared.constraints import MAX_SESSION_ALLOWANCE, MIN_REMAINING_SESSIONS


class MembershipORM(BaseORM):
  __tablename__ = "memberships"
  __table_args__ = (
    CheckConstraint("last_valid_date >= purchase_date", name="date_order"),
    CheckConstraint(
      f"remaining_sessions BETWEEN {MIN_REMAINING_SESSIONS} AND {MAX_SESSION_ALLOWANCE} "
      "AND remaining_sessions = CAST(remaining_sessions AS INTEGER)",
      name="remaining_sessions",
    ),
  )

  client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
  plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
  purchase_date: Mapped[date]
  last_valid_date: Mapped[date]
  remaining_sessions: Mapped[int | None]
