from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import SessionDep
from app.api.periods import StaffDep
from app.api.schemas import Out
from app.business.remuneration import NUMBERS
from app.data.period import RoundDB
from app.data.remuneration import RegulationDB, RemunerationDB

router = APIRouter(prefix="/remuneration", tags=["Thống kê thù lao"])


class LecturerOut(Out):
    id: int
    name: str
    degree: str | None


class NumbersOut(Out):
    supervised: int
    paid: int
    chair: int
    secretary: int
    reviewer: int


class RowOut(NumbersOut):
    lecturer: LecturerOut
    adjusted: bool


class TableOut(BaseModel):
    year: str
    round: int
    limit: int
    rows: list[RowOut]
    total: NumbersOut


@router.get("")
def read_remuneration(round_id: int, user: StaffDep, session: SessionDep) -> TableOut:
    rounds, regulations = RoundDB(session), RegulationDB(session)
    round_ = rounds.read(round_id)
    rows = round_.remuneration(rounds, regulations, RemunerationDB(session))
    columns = zip(*(row.numbers() for row in rows), strict=True)
    totals = [sum(column) for column in columns] or [0] * len(NUMBERS)
    return TableOut(
        year=round_.period.year,
        round=round_.number,
        limit=round_.paid_limit(regulations),
        rows=[RowOut.model_validate(row) for row in rows],
        total=NumbersOut(**dict(zip(NUMBERS, totals, strict=True))),
    )
