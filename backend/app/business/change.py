from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.clock import today
from app.business.errors import Invalid, Refused
from app.business.form import Approval, ApprovalForm, Guided
from app.business.period import Enrollment
from app.business.status import FormStatus
from app.business.topic import MAX_TITLE, Topic

if TYPE_CHECKING:
    from app.data.form import FormDB


class TopicChange(Guided, ApprovalForm):
    __tablename__ = "topic_changes"

    CODE = "Mẫu 1.1"
    NAME = "Phiếu thay đổi đề tài"
    TITLE = "Phiếu đăng ký thay đổi đề tài khóa luận tốt nghiệp"
    TEMPLATE = "mau_1_1.docx"
    LATE = "Đợt khóa luận đã kết thúc"

    id: Mapped[int] = mapped_column(ForeignKey(ApprovalForm.id), primary_key=True)
    new_title: Mapped[str | None] = mapped_column(String(MAX_TITLE))
    new_description: Mapped[str | None]
    enrollment_id: Mapped[int] = mapped_column(ForeignKey(Enrollment.id))
    topic_id: Mapped[int] = mapped_column(ForeignKey(Topic.id))
    enrollment: Mapped[Enrollment] = relationship()
    topic: Mapped[Topic] = relationship()

    __mapper_args__ = {"polymorphic_identity": "topic_change"}

    @staticmethod
    def blank(enrollment: Enrollment) -> TopicChange:
        return TopicChange(
            created_on=today(),
            status=FormStatus.DRAFT,
            author=enrollment.student,
            enrollment=enrollment,
            topic=enrollment.registration.topic,
        )

    @staticmethod
    def open(forms: FormDB, enrollment: Enrollment) -> TopicChange:
        if not enrollment.has_topic():
            raise Refused(
                "Bạn lập phiếu thay đổi đề tài sau khi phiếu đăng ký được BCN Khoa đồng ý."
            )
        forms.enrollments.lock(enrollment)
        form = next((item for item in forms.read_changes(enrollment) if not item.is_done()), None)
        if form is None:
            form = TopicChange.blank(enrollment)
            forms.add(form)
        forms.lock(form)
        return form

    @property
    def page(self) -> str:
        return f"/topic-change?form={self.id}"

    def is_done(self) -> bool:
        return self.status == FormStatus.DONE

    def is_late(self, forms: FormDB) -> bool:
        return self.enrollment.period.is_ended()

    def write(self, title: str, description: str) -> None:
        self.check_editable()
        self.new_title, self.new_description = title.strip(), description.strip()
        if len(self.new_title) > MAX_TITLE:
            raise Invalid(f"Tên đề tài dài tối đa {MAX_TITLE} ký tự.")

    def check_content(self, forms: FormDB) -> None:
        self.check_deadline(forms)
        if not self.new_title:
            raise Invalid("Hãy nhập tên đề tài mới.")
        if not self.new_description:
            raise Invalid("Hãy nhập mô tả đề tài mới.")
        current = (self.topic.title, self.topic.description)
        if (self.new_title, self.new_description) == current:
            raise Invalid("Tên và mô tả mới giống đề tài hiện tại.")

    def printed(self) -> dict[str, object]:
        return {**super().printed(), "new_title": self.new_title}

    def complete(self, forms: FormDB) -> None:
        super().complete(forms)
        self.topic.rename(forms.topics, self.new_title, self.new_description)

    def next_step(self, forms: FormDB, approval: Approval) -> str:
        if not self.is_done():
            return super().next_step(forms, approval)
        return f"Đề tài của bạn đã đổi theo phiếu. Tên đề tài: {self.new_title}."
