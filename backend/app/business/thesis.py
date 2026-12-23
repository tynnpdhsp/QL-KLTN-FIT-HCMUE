from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.clock import now
from app.business.errors import Invalid, Refused
from app.business.log import ActivityLog, Email
from app.business.period import Deadline, Enrollment, Round
from app.business.status import RoleName, ScanStatus
from app.business.user import Lecturer, User
from app.config import settings
from app.infrastructure import storage

if TYPE_CHECKING:
    from fastapi import UploadFile

    from app.data.thesis import ThesisDB

MAX_DUPLICATE = 20


def read_percent(text: str | None) -> int:
    text = (text or "").strip()
    if not (text.isascii() and text.isdigit()) or int(text) > 100:
        raise Invalid("Tỷ lệ trùng lặp phải là số nguyên từ 0 đến 100.")
    return int(text)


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

    @staticmethod
    def search(theses: ThesisDB, round_: Round, result: str | None = None) -> Sequence[Thesis]:
        return theses.read_list(round_, result)

    @staticmethod
    def round_of(enrollment: Enrollment) -> Round:
        if enrollment.round is None:
            raise Refused("Bạn chưa được xếp vào đợt báo cáo nào.")
        return enrollment.round

    @staticmethod
    def submit(
        theses: ThesisDB,
        deadline: Deadline,
        enrollment: Enrollment,
        docx: UploadFile | None,
        pdf: UploadFile | None,
    ) -> None:
        thesis = Thesis(enrollment=enrollment, round=Thesis.round_of(enrollment))
        thesis.receive(deadline, docx, pdf)
        theses.add(thesis)

    def resubmit(
        self,
        theses: ThesisDB,
        deadline: Deadline,
        docx: UploadFile | None,
        pdf: UploadFile | None,
    ) -> None:
        if theses.has_council(self):
            raise Refused("Khóa luận đã có hội đồng chấm nên không nộp lại được.")
        self.receive(deadline, docx, pdf)
        self.scan = None
        theses.update(self)

    def receive(self, deadline: Deadline, docx: UploadFile | None, pdf: UploadFile | None) -> None:
        if deadline.is_locked():
            raise Refused("Đã qua hạn nộp khóa luận.")
        if docx is None or pdf is None:
            raise Invalid("Hãy chọn đủ tệp .docx và tệp .pdf.")
        keys = [self.keep(docx, "docx"), self.keep(pdf, "pdf")]
        self.docx, self.pdf = keys
        self.submitted_at = now()

    def attach_scan(
        self,
        theses: ThesisDB,
        user: User,
        file: UploadFile | None,
        percent: str | None,
        seen_at: datetime | None = None,
    ) -> None:
        self.enrollment.period.check_open()
        theses.lock(self.enrollment)
        theses.refresh(self)
        if theses.has_council(self):
            raise Refused("Khóa luận đã có hội đồng chấm nên không quét lại được.")
        if seen_at not in (None, self.submitted_at):
            raise Refused("SV vừa nộp lại khóa luận. Hãy tải bản mới rồi quét lại.")
        if file is None:
            raise Invalid("Hãy chọn tệp kết quả quét.")
        value, key = read_percent(percent), self.keep(file, "pdf")
        old = self.scan.percent if self.scan else None
        scan = self.scan or ScanResult(thesis=self)
        scan.file, scan.percent = key, value
        scan.result = scan.decide()
        theses.save_scan(scan)
        self.tell_student(theses, scan)
        if old is not None:
            student = self.enrollment.student
            content = f"Khóa luận của {student.name}, {student.code}: từ {old}% thành {value}%"
            ActivityLog.write(theses.logs, user, "Quét lại khóa luận", content)

    def tell_student(self, theses: ThesisDB, scan: ScanResult) -> None:
        student = self.enrollment.student
        text = f"Khóa luận của bạn có tỷ lệ trùng lặp {scan.percent}%, kết quả {scan.result}."
        if scan.result == ScanStatus.FAILED:
            text += " Bạn sửa rồi nộp lại trong hạn nộp."
        body = f"Chào {student.name},\n\n{text}\n\nXem tại: {settings.site_url}/thesis"
        Email.send(theses.emails, student, "Kết quả kiểm tra đạo văn khóa luận", body)

    def visible_to(self, theses: ThesisDB, user: User) -> bool:
        heads = user.has_role(RoleName.DEPARTMENT) and isinstance(user, Lecturer)
        topic = self.enrollment.registration.topic
        return (
            user.id == self.enrollment.student_id
            or user.has_role(RoleName.ADMIN)
            or user.id in [item.lecturer_id for item in self.enrollment.supervisors]
            or (heads and user.department_id == topic.department_id)
            or theses.has_member(self, user)
        )

    def files(self) -> dict[str, tuple[str, str]]:
        code = self.enrollment.student.code
        name = f"Khoa_luan_{code}"
        files = {"docx": (self.docx, name), "pdf": (self.pdf, name)}
        if self.scan:
            files["scan"] = (self.scan.file, f"Ket_qua_quet_{code}")
        return files

    def keep(self, upload: UploadFile, kind: str) -> str:
        return storage.save(upload, [kind], self.enrollment.period.max_file_mb or 20)


class ScanResult(Base):
    __tablename__ = "Kết quả quét"

    id: Mapped[int] = mapped_column("mã kết quả quét", primary_key=True)
    file: Mapped[str] = mapped_column("tệp kết quả", String(500))
    percent: Mapped[int] = mapped_column("tỷ lệ trùng lặp")
    result: Mapped[str] = mapped_column("kết quả", String(20))
    thesis_id: Mapped[int] = mapped_column("mã khóa luận", ForeignKey(Thesis.id))
    thesis: Mapped[Thesis] = relationship(back_populates="scan")

    def decide(self) -> ScanStatus:
        return ScanStatus.PASSED if self.percent <= MAX_DUPLICATE else ScanStatus.FAILED
