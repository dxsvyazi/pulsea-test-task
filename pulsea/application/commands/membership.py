from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class PurchaseMembershipCommand:
  client_id: int
  plan_id: int
