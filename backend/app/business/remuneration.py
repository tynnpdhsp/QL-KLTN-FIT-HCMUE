from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.period import Round
from app.business.user import Lecturer


class Regulation(Base):
    __tablename__ = "Mức quy định"

    id: Mapped[int] = mapped_column("mã mức quy định", primary_key=True)
    max_paid_topics: Mapped[int] = mapped_column("số đề tài tối đa được thanh toán")
    pass_score: Mapped[Decimal] = mapped_column("mức điểm đạt", Numeric(3, 1))
    effective_on: Mapped[date] = mapped_column("ngày áp dụng")
    quotas: Mapped[list[RegulationQuota]] = relationship(back_populates="regulation")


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
