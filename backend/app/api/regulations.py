from datetime import date
from decimal import Decimal

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import AdminDep, SessionDep
from app.business.remuneration import RANKS, Regulation
from app.data.period import PeriodDB
from app.data.remuneration import RegulationDB

router = APIRouter(prefix="/regulations", tags=["Mức quy định"])


class QuotaIn(BaseModel):
    rank: str
    max_students: int | None = None


class RegulationIn(BaseModel):
    quotas: list[QuotaIn] = []
    max_paid_topics: int | None = None
    pass_score: Decimal | None = None


class RegulationOut(BaseModel):
    quotas: list[QuotaIn]
    max_paid_topics: int
    pass_score: float
    effective_on: date


def show(regulation: Regulation) -> RegulationOut:
    limits = regulation.limits()
    return RegulationOut(
        quotas=[QuotaIn(rank=rank, max_students=limits.get(rank)) for rank in RANKS],
        max_paid_topics=regulation.max_paid_topics,
        pass_score=float(regulation.pass_score),
        effective_on=regulation.effective_on,
    )


@router.get("")
def read_regulation(user: AdminDep, session: SessionDep) -> RegulationOut | None:
    regulation = RegulationDB(session).find_latest()
    return show(regulation) if regulation else None


@router.post("")
def change_regulation(body: RegulationIn, user: AdminDep, session: SessionDep) -> RegulationOut:
    limits = {item.rank: item.max_students for item in body.quotas}
    return show(
        Regulation.change(
            RegulationDB(session),
            PeriodDB(session),
            limits,
            body.max_paid_topics,
            body.pass_score,
        )
    )
