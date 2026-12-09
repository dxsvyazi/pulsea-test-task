from typing import Final

MAX_ENTITY_ID: Final[int] = 2**63 - 1
MAX_NAME_LEN: Final[int] = 250

MIN_PHONE_DIGITS: Final[int] = 2
MAX_PHONE_DIGITS: Final[int] = 15

MIN_PLAN_DURATION_DAYS: Final[int] = 1
MAX_PLAN_DURATION_DAYS: Final[int] = 366

MIN_SESSION_ALLOWANCE: Final[int] = 1
MAX_SESSION_ALLOWANCE: Final[int] = 1000
MIN_REMAINING_SESSIONS: Final[int] = 0

MIN_PLAN_PRICE_RUBLES: Final[int] = 0
MAX_PLAN_PRICE_RUBLES: Final[int] = 1_000_000
