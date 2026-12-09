from sqlalchemy import CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from pulsea.infrastructure.models.base import BaseORM
from pulsea.shared.constraints import MAX_NAME_LEN, MAX_PHONE_DIGITS, MIN_PHONE_DIGITS


class ClientORM(BaseORM):
  __tablename__ = "clients"
  __table_args__ = (
    CheckConstraint(f"name = trim(name) AND length(name) BETWEEN 1 AND {MAX_NAME_LEN}", name="name"),
    CheckConstraint(
      f"length(phone) BETWEEN {MIN_PHONE_DIGITS + 1} AND {MAX_PHONE_DIGITS + 1}",
      name="phone_length",
    ),
    CheckConstraint(
      "substr(phone, 1, 2) GLOB '+[1-9]' AND substr(phone, 2) NOT GLOB '*[^0-9]*' AND instr(phone, char(0)) = 0",
      name="phone_format",
    ).ddl_if(dialect="sqlite"),
  )

  name: Mapped[str] = mapped_column(String(MAX_NAME_LEN))
  phone: Mapped[str] = mapped_column(String(MAX_PHONE_DIGITS + 1), unique=True)
