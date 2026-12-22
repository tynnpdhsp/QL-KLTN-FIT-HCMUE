from __future__ import annotations

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.period import Period
from app.business.user import Department, Lecturer, Student


class Topic(Base):
    __tablename__ = "Đề tài"

    id: Mapped[int] = mapped_column("mã đề tài", primary_key=True)
    title: Mapped[str] = mapped_column("tên đề tài", String(500))
    description: Mapped[str] = mapped_column("mô tả")
    status: Mapped[str] = mapped_column("trạng thái duyệt", String(30))
    comment: Mapped[str | None] = mapped_column("ý kiến của Bộ môn")
    period_id: Mapped[int] = mapped_column("mã đợt khóa luận", ForeignKey(Period.id))
    lecturer_id: Mapped[int] = mapped_column("mã GV ra đề tài", ForeignKey(Lecturer.id))
    department_id: Mapped[int] = mapped_column("mã bộ môn", ForeignKey(Department.id))
    student_id: Mapped[int | None] = mapped_column("mã SV đề xuất", ForeignKey(Student.id))
    period: Mapped[Period] = relationship()
    lecturer: Mapped[Lecturer] = relationship(foreign_keys=[lecturer_id])
    department: Mapped[Department] = relationship()
    student: Mapped[Student | None] = relationship(foreign_keys=[student_id])
