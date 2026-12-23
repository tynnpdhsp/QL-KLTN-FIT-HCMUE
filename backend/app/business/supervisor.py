from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.period import Enrollment
from app.business.user import Lecturer


class Supervisor(Base):
    __tablename__ = "Người hướng dẫn"

    id: Mapped[int] = mapped_column("mã người hướng dẫn", primary_key=True)
    role: Mapped[str] = mapped_column("vai trò hướng dẫn", String(20))
    paid: Mapped[bool | None] = mapped_column("hưởng thù lao")
    enrollment_id: Mapped[int] = mapped_column("mã SV của đợt", ForeignKey(Enrollment.id))
    lecturer_id: Mapped[int] = mapped_column("mã GV", ForeignKey(Lecturer.id))
    enrollment: Mapped[Enrollment] = relationship()
    lecturer: Mapped[Lecturer] = relationship()


def count_load(enrollments: Iterable[Enrollment]) -> float:
    return sum(1 / max(1, len(item.supervisors)) for item in enrollments)
