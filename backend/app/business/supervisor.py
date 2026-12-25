from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.clock import today
from app.business.period import Enrollment, Period
from app.business.user import Lecturer

if TYPE_CHECKING:
    from app.data.remuneration import RegulationDB
    from app.data.supervisor import SupervisorDB


class Supervisor(Base):
    __tablename__ = "Người hướng dẫn"

    id: Mapped[int] = mapped_column("mã người hướng dẫn", primary_key=True)
    role: Mapped[str] = mapped_column("vai trò hướng dẫn", String(20))
    paid: Mapped[bool | None] = mapped_column("hưởng thù lao")
    enrollment_id: Mapped[int] = mapped_column("mã SV của đợt", ForeignKey(Enrollment.id))
    lecturer_id: Mapped[int] = mapped_column("mã GV", ForeignKey(Lecturer.id))
    enrollment: Mapped[Enrollment] = relationship()
    lecturer: Mapped[Lecturer] = relationship()


@dataclass(frozen=True)
class Load:
    quota: int | None
    alone: float
    shared: float

    @staticmethod
    def with_one_more(
        supervisors: SupervisorDB, regulations: RegulationDB, lecturer: Lecturer, period: Period
    ) -> Load:
        count = count_load(supervisors.read_guided(lecturer, period))
        return Load(find_quota(regulations, lecturer), count + 1, count + 0.5)


def count_load(enrollments: Iterable[Enrollment]) -> float:
    return sum(1 / len(item.registration.guides()) for item in enrollments)


def find_quota(regulations: RegulationDB, lecturer: Lecturer) -> int | None:
    regulation = regulations.find(today())
    return regulation.quota_of(lecturer) if regulation else None
