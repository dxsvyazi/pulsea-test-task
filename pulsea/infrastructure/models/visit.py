from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from pulsea.infrastructure.models.base import BaseORM


class VisitORM(BaseORM):
  __tablename__ = "visits"

  membership_id: Mapped[int] = mapped_column(ForeignKey("memberships.id"), index=True)
  checked_in_at: Mapped[datetime]
