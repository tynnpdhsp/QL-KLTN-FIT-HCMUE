from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.clock import today
from app.business.errors import Invalid
from app.business.period import Enrollment, Round, is_within
from app.business.status import Degree, Duty, Title
from app.business.text import name_order
from app.business.user import Lecturer

if TYPE_CHECKING:
    from app.business.council import CouncilMember
    from app.data.period import PeriodDB
    from app.data.remuneration import RegulationDB, RemunerationDB

NUMBERS = ("supervised", "paid", "chair", "secretary", "reviewer")
RANKS = (*Degree, *Title)
MAX_QUOTA = 100
TENTH = Decimal("0.1")
DUTIES = {Duty.CHAIR: "chair", Duty.SECRETARY: "secretary", Duty.REVIEWER: "reviewer"}


def is_quota(value: int | None) -> bool:
    return is_within(value, 1, MAX_QUOTA)


def is_score(value: Decimal) -> bool:
    return 0 <= value <= 10 and value == value.quantize(TENTH)


class Regulation(Base):
    __tablename__ = "Mức quy định"

    id: Mapped[int] = mapped_column("mã mức quy định", primary_key=True)
    max_paid_topics: Mapped[int] = mapped_column("số đề tài tối đa được thanh toán")
    pass_score: Mapped[Decimal] = mapped_column("mức điểm đạt", Numeric(3, 1))
    effective_on: Mapped[date] = mapped_column("ngày áp dụng")
    quotas: Mapped[list[RegulationQuota]] = relationship(back_populates="regulation")

    @staticmethod
    def search(regulations: RegulationDB, day: date) -> Regulation:
        return regulations.read(day)

    @staticmethod
    def change(
        regulations: RegulationDB,
        periods: PeriodDB,
        limits: Mapping[str, int | None],
        max_paid_topics: int | None,
        pass_score: Decimal | None,
    ) -> Regulation:
        if limits.keys() != set(RANKS) or not all(map(is_quota, limits.values())):
            raise Invalid(f"Số SV tối đa phải là số nguyên từ 1 đến {MAX_QUOTA}.")
        if not is_quota(max_paid_topics):
            raise Invalid(f"Số đề tài tối đa phải là số nguyên từ 1 đến {MAX_QUOTA}.")
        if pass_score is None or not is_score(pass_score):
            raise Invalid("Mức điểm đạt phải từ 0 đến 10, tối đa một chữ số thập phân.")
        latest = regulations.find_latest()
        if latest and latest.values() == (limits, max_paid_topics, pass_score):
            return latest
        regulation = Regulation(
            max_paid_topics=max_paid_topics,
            pass_score=pass_score,
            effective_on=Regulation.next_start(periods),
            quotas=[RegulationQuota(degree=rank, max_students=limits[rank]) for rank in RANKS],
        )
        regulations.add(regulation)
        return regulation

    @staticmethod
    def next_start(periods: PeriodDB) -> date:
        # Số liệu của đợt vừa kết thúc lấy theo mức của hôm nay, nên khi đó mức mới chờ tới mai.
        return today() + timedelta(days=periods.has_ended_on(today()))

    def values(self) -> tuple[dict[str, int], int, Decimal]:
        return self.limits(), self.max_paid_topics, self.pass_score

    def limits(self) -> dict[str, int]:
        return {item.degree: item.max_students for item in self.quotas}

    def quota_of(self, lecturer: Lecturer) -> int | None:
        limits = self.limits()
        return limits.get(lecturer.title or "") or limits.get(lecturer.degree or "")


class RegulationQuota(Base):
    __tablename__ = "Số SV hướng dẫn tối đa"

    regulation_id: Mapped[int] = mapped_column(
        "mã mức quy định", ForeignKey(Regulation.id), primary_key=True
    )
    degree: Mapped[str] = mapped_column("học vị hoặc học hàm", String(30), primary_key=True)
    max_students: Mapped[int] = mapped_column("số SV tối đa")
    regulation: Mapped[Regulation] = relationship(back_populates="quotas")


class Remuneration(Base):
    __tablename__ = "Thống kê thù lao"

    id: Mapped[int] = mapped_column("mã thống kê thù lao", primary_key=True)
    supervised: Mapped[int] = mapped_column("số đề tài hướng dẫn")
    paid: Mapped[int] = mapped_column("số đề tài được thanh toán")
    chair: Mapped[int] = mapped_column("số lần làm Chủ tịch")
    secretary: Mapped[int] = mapped_column("số lần làm Thư ký")
    reviewer: Mapped[int] = mapped_column("số lần làm Ủy viên phản biện")
    round_id: Mapped[int] = mapped_column("mã đợt báo cáo", ForeignKey(Round.id))
    lecturer_id: Mapped[int] = mapped_column("mã GV", ForeignKey(Lecturer.id))
    round: Mapped[Round] = relationship()
    lecturer: Mapped[Lecturer] = relationship()

    @staticmethod
    def search(adjusted: RemunerationDB, round_: Round) -> Sequence[Remuneration]:
        return adjusted.read_list(round_)

    @staticmethod
    def tally(
        round_: Round, enrollments: Iterable[Enrollment], graders: Iterable[CouncilMember]
    ) -> list[Remuneration]:
        counts: dict[Lecturer, Counter[str]] = defaultdict(Counter)
        for enrollment in enrollments:
            counts[enrollment.paid_supervisor().lecturer]["supervised"] += 1
        for member in graders:
            if member.duty in DUTIES:
                counts[member.lecturer][DUTIES[member.duty]] += 1
        return [
            Remuneration(round=round_, lecturer=lecturer, **{name: count[name] for name in NUMBERS})
            for lecturer, count in counts.items()
        ]

    @property
    def adjusted(self) -> bool:
        return self.id is not None

    def numbers(self) -> list[int]:
        return [getattr(self, name) for name in NUMBERS]

    def place(self) -> tuple[str, str]:
        return name_order(self.lecturer.name)
