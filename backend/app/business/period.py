from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.clock import now
from app.business.user import Student

if TYPE_CHECKING:
    from app.business.registration import Registration
    from app.business.supervisor import Supervisor


class Period(Base):
    __tablename__ = "Đợt khóa luận"

    id: Mapped[int] = mapped_column("mã đợt khóa luận", primary_key=True)
    year: Mapped[str] = mapped_column("năm học", String(20))
    extension_months: Mapped[int | None] = mapped_column("số tháng gia hạn")
    extension_until: Mapped[date | None] = mapped_column("ngày kết thúc gia hạn")
    remind_days: Mapped[int | None] = mapped_column("số ngày nhắc trước hạn")
    max_file_mb: Mapped[int | None] = mapped_column("dung lượng tệp tối đa")
    ended_on: Mapped[date | None] = mapped_column("ngày kết thúc")
    rounds: Mapped[list[Round]] = relationship(back_populates="period", order_by="Round.number")
    deadlines: Mapped[list[Deadline]] = relationship(
        back_populates="period", order_by="Deadline.id"
    )


class Round(Base):
    __tablename__ = "Đợt báo cáo"

    id: Mapped[int] = mapped_column("mã đợt báo cáo", primary_key=True)
    number: Mapped[int] = mapped_column("số thứ tự")
    period_id: Mapped[int] = mapped_column("mã đợt khóa luận", ForeignKey(Period.id))
    period: Mapped[Period] = relationship(back_populates="rounds")


class Deadline(Base):
    __tablename__ = "Lần nộp"

    id: Mapped[int] = mapped_column("mã lần nộp", primary_key=True)
    name: Mapped[str] = mapped_column("tên lần nộp", String(100))
    due_at: Mapped[datetime | None] = mapped_column("hạn nộp")
    required: Mapped[bool] = mapped_column("tính bắt buộc")
    period_id: Mapped[int] = mapped_column("mã đợt khóa luận", ForeignKey(Period.id))
    round_id: Mapped[int | None] = mapped_column("mã đợt báo cáo", ForeignKey(Round.id))
    period: Mapped[Period] = relationship(back_populates="deadlines")
    round: Mapped[Round | None] = relationship()

    def is_locked(self) -> bool:
        return self.due_at is not None and now() > self.due_at


class Enrollment(Base):
    __tablename__ = "SV của đợt"

    id: Mapped[int] = mapped_column("mã SV của đợt", primary_key=True)
    student_id: Mapped[int] = mapped_column("mã SV", ForeignKey(Student.id))
    period_id: Mapped[int] = mapped_column("mã đợt khóa luận", ForeignKey(Period.id))
    round_id: Mapped[int | None] = mapped_column("mã đợt báo cáo", ForeignKey(Round.id))
    student: Mapped[Student] = relationship()
    period: Mapped[Period] = relationship()
    round: Mapped[Round | None] = relationship()
    registration: Mapped[Registration | None] = relationship(
        "Registration", uselist=False, viewonly=True
    )
    supervisors: Mapped[list[Supervisor]] = relationship(
        "Supervisor", viewonly=True, order_by="Supervisor.role"
    )
