from datetime import datetime

from pydantic import BaseModel


class RecordVisitResponse(BaseModel):
  remaining_sessions: int | None


class VisitResponse(BaseModel):
  id: int
  membership_id: int
  checked_in_at: datetime
