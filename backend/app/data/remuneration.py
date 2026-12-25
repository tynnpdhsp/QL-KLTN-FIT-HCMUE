from collections.abc import Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.business.errors import Missing
from app.business.period import Round
from app.business.remuneration import Regulation, Remuneration


class RegulationDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find(self, day: date) -> Regulation | None:
        query = (
            select(Regulation)
            .where(Regulation.effective_on <= day)
            .order_by(Regulation.effective_on.desc(), Regulation.id.desc())
            .limit(1)
        )
        return self.session.scalars(query).one_or_none()

    def read(self, day: date) -> Regulation:
        regulation = self.find(day)
        if regulation is None:
            raise Missing("Chưa có mức quy định áp dụng cho năm học này.")
        return regulation

    def find_latest(self) -> Regulation | None:
        latest = (Regulation.effective_on.desc(), Regulation.id.desc())
        return self.session.scalars(select(Regulation).order_by(*latest).limit(1)).one_or_none()

    def add(self, regulation: Regulation) -> None:
        self.session.add(regulation)
        self.session.flush()


class RemunerationDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read_list(self, round_: Round) -> Sequence[Remuneration]:
        query = (
            select(Remuneration)
            .where(Remuneration.round_id == round_.id)
            .options(selectinload(Remuneration.lecturer))
        )
        return self.session.scalars(query).all()
