from datetime import date, datetime
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("Asia/Ho_Chi_Minh")
fixed: datetime | None = None


def now() -> datetime:
    return fixed or datetime.now(ZONE).replace(tzinfo=None, microsecond=0)


def today() -> date:
    return now().date()
