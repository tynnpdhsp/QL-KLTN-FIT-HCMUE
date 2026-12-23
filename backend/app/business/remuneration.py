from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING
from unicodedata import combining, normalize

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.period import Enrollment, Round
from app.business.status import Duty
from app.business.user import Lecturer

if TYPE_CHECKING:
    from app.business.council import CouncilMember
    from app.data.remuneration import RegulationDB, RemunerationDB

NUMBERS = ("supervised", "paid", "chair", "secretary", "reviewer")
DUTIES = {Duty.CHAIR: "chair", Duty.SECRETARY: "secretary", Duty.REVIEWER: "reviewer"}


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

    def quota_of(self, lecturer: Lecturer) -> int | None:
        limits = {item.degree: item.max_students for item in self.quotas}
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
        letters = normalize("NFD", self.lecturer.name.casefold().replace("đ", "d"))
        plain = "".join(letter for letter in letters if not combining(letter))
        return plain.split()[-1], plain
