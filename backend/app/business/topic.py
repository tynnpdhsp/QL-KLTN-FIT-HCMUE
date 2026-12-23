from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.errors import Invalid, Refused
from app.business.period import Period
from app.business.status import TopicStatus
from app.business.user import Department, Lecturer, Student, User

if TYPE_CHECKING:
    from app.data.topic import TopicDB

MAX_TITLE = 500


class Topic(Base):
    __tablename__ = "Đề tài"

    id: Mapped[int] = mapped_column("mã đề tài", primary_key=True)
    title: Mapped[str] = mapped_column("tên đề tài", String(MAX_TITLE))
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

    @staticmethod
    def search(
        topics: TopicDB,
        period: Period,
        viewer: User | Department,
        status: TopicStatus | None = None,
    ) -> Sequence[Topic]:
        return topics.read_list(period, viewer, status)

    @staticmethod
    def add(topics: TopicDB, topic: Topic) -> None:
        topic.fill(topic.title, topic.description)
        if topic.department is None:
            raise Invalid("Hãy chọn bộ môn phụ trách.")
        if topic.student_id is not None:
            free = {student.id for student in topics.read_free_students(topic.period)}
            if topic.student_id not in free:
                raise Invalid("SV này đã có đề tài hoặc không có trong đợt khóa luận.")
        topic.status = TopicStatus.WAITING
        topics.add(topic)

    def edit(self, topics: TopicDB, title: str, description: str) -> None:
        self.period.check_open()
        topics.lock(self)
        if topics.has_registration(self):
            raise Refused("Đề tài đang có phiếu đăng ký nên không sửa được.")
        self.fill(title, description)
        topics.update(self)

    def withdraw(self, topics: TopicDB) -> None:
        self.period.check_open()
        topics.lock(self)
        if topics.has_registration(self):
            raise Refused("Đề tài đang có phiếu đăng ký nên không gỡ được.")
        self.status = TopicStatus.WITHDRAWN
        topics.update(self)

    def resubmit(self, topics: TopicDB) -> None:
        self.period.check_open()
        if self.status != TopicStatus.REJECTED:
            raise Refused("Đề tài này không cần gửi lại.")
        self.status = TopicStatus.WAITING
        topics.update(self)

    def review(self, topics: TopicDB, approve: bool, comment: str | None) -> None:
        self.period.check_open()
        if self.status != TopicStatus.WAITING:
            raise Refused("Đề tài này đã được xử lý.")
        comment = (comment or "").strip() or None
        if not approve and comment is None:
            raise Invalid("Hãy nhập ý kiến khi không duyệt.")
        self.status = TopicStatus.APPROVED if approve else TopicStatus.REJECTED
        self.comment = comment
        topics.update(self)

    def fill(self, title: str, description: str) -> None:
        title, description = title.strip(), description.strip()
        if not title:
            raise Invalid("Hãy nhập tên đề tài.")
        if len(title) > MAX_TITLE:
            raise Invalid(f"Tên đề tài dài tối đa {MAX_TITLE} ký tự.")
        if not description:
            raise Invalid("Hãy nhập mô tả đề tài.")
        self.title, self.description = title, description
