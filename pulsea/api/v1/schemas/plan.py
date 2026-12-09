from pydantic import BaseModel


class PlanResponse(BaseModel):
  id: int
  name: str
  session_allowance: int | None
  duration_days: int
  price_rubles: int
