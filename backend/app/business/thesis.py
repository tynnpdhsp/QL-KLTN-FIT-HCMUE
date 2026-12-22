from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.period import Enrollment, Round


class Thesis(Base):
    __tablename__ = "Khóa luận"

    id: Mapped[int] = mapped_column("mã khóa luận", primary_key=True)
    docx: Mapped[str] = mapped_column("tệp .docx", String(500))
    pdf: Mapped[str] = mapped_column("tệp .pdf", String(500))
    submitted_at: Mapped[datetime] = mapped_column("ngày nộp")
    enrollment_id: Mapped[int] = mapped_column("mã SV của đợt", ForeignKey(Enrollment.id))
    round_id: Mapped[int] = mapped_column("mã đợt báo cáo", ForeignKey(Round.id))
    enrollment: Mapped[Enrollment] = relationship()
    round: Mapped[Round] = relationship()
    scan: Mapped[ScanResult | None] = relationship(
        back_populates="thesis", cascade="all, delete-orphan"
    )


class ScanResult(Base):
    __tablename__ = "Kết quả quét"

    id: Mapped[int] = mapped_column("mã kết quả quét", primary_key=True)
    file: Mapped[str] = mapped_column("tệp kết quả", String(500))
    percent: Mapped[int] = mapped_column("tỷ lệ trùng lặp")
    result: Mapped[str] = mapped_column("kết quả", String(20))
    thesis_id: Mapped[int] = mapped_column("mã khóa luận", ForeignKey(Thesis.id))
    thesis: Mapped[Thesis] = relationship(back_populates="scan")
