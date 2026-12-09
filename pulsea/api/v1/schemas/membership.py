from datetime import date

from pydantic import BaseModel, Field

from pulsea.shared.constraints import MAX_ENTITY_ID


class PurchaseMembershipRequest(BaseModel):
  plan_id: int = Field(strict=True, gt=0, le=MAX_ENTITY_ID)


class MembershipResponse(BaseModel):
  id: int
  client_id: int
  plan_id: int
  purchase_date: date
  last_valid_date: date
  remaining_sessions: int | None
