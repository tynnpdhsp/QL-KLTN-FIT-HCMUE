from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.clock import today
from app.business.errors import Invalid, Refused
from app.business.form import Approval, ApprovalForm, Guided
from app.business.period import Deadline, Enrollment, show
from app.business.status import DeadlineName, FormStatus, Level
from app.business.user import User

if TYPE_CHECKING:
    from app.data.form import FormDB


class ExtensionRequest(Guided, ApprovalForm):
    __tablename__ = "extension_requests"

    CODE = "Mẫu 1.2"
    NAME = "Đơn gia hạn"
    TITLE = "Đơn đăng ký gia hạn thời gian thực hiện khóa luận tốt nghiệp"
    TEMPLATE = "mau_1_2.docx"
    DEADLINE = DeadlineName.EXTENSION
    LATE = "Đã qua hạn nộp đơn gia hạn"
    AFTER = (Level.DEAN,)

    id: Mapped[int] = mapped_column(ForeignKey(ApprovalForm.id), primary_key=True)
    reason: Mapped[str | None]
    extension_months: Mapped[int]
    extension_until: Mapped[date]
    enrollment_id: Mapped[int] = mapped_column(ForeignKey(Enrollment.id))
    enrollment: Mapped[Enrollment] = relationship()

    __mapper_args__ = {"polymorphic_identity": "extension_request"}

    @staticmethod
    def refusal_for(enrollment: Enrollment) -> str | None:
        if enrollment.round is None:
            return "Bạn lập đơn gia hạn sau khi đề cương được hội đồng thông qua."
        if enrollment.round.number != 1:
            return "Bạn đã ở đợt báo cáo 2 nên không lập đơn gia hạn được nữa."
        if enrollment.period.extension_months is None:
            return "Khoa chưa đặt thời gian gia hạn nên bạn chưa lập được đơn."
        return None

    @staticmethod
    def blank(enrollment: Enrollment) -> ExtensionRequest:
        form = ExtensionRequest(
            created_on=today(),
            status=FormStatus.DRAFT,
            author=enrollment.student,
            enrollment=enrollment,
        )
        form.take_term()
        return form

    @staticmethod
    def open(forms: FormDB, enrollment: Enrollment) -> ExtensionRequest:
        refusal = ExtensionRequest.refusal_for(enrollment)
        if refusal:
            raise Refused(refusal)
        form = forms.find_extension(enrollment)
        if form is None:
            form = ExtensionRequest.blank(enrollment)
            if not forms.add(form):
                form = forms.find_extension(enrollment)
        forms.lock(form)
        return form

    @property
    def page(self) -> str:
        return "/extension"

    def deadline(self, forms: FormDB) -> Deadline:
        period = self.enrollment.period
        return forms.deadlines.read_one(period, DeadlineName.EXTENSION, period.rounds[0])

    def take_term(self) -> None:
        period = self.enrollment.period
        self.extension_months, self.extension_until = (
            period.extension_months,
            period.extension_until,
        )

    def term_for(self, viewer: User) -> tuple[int, date]:
        if self.is_editable() and viewer.id == self.author_id:
            period = self.enrollment.period
            return period.extension_months, period.extension_until
        return self.extension_months, self.extension_until

    def write(self, reason: str) -> None:
        self.check_editable()
        self.reason = reason.strip()
        self.take_term()

    def check_content(self, forms: FormDB) -> None:
        self.check_deadline(forms)
        if not self.reason:
            raise Invalid("Hãy nhập lý do gia hạn.")
        self.take_term()

    def printed(self) -> dict[str, object]:
        until = self.extension_until
        return {
            **super().printed(),
            "months": f"{self.extension_months:02}",
            "until": f"{until:%d} tháng {until:%m} năm {until:%Y}",
            "reason": (self.reason or "").splitlines(),
        }

    def complete(self, forms: FormDB) -> None:
        super().complete(forms)
        self.enrollment.move_to_second_round()

    def next_step(self, forms: FormDB, approval: Approval) -> str:
        if self.status != FormStatus.DONE:
            return super().next_step(forms, approval)
        enrollment = self.enrollment
        deadline = forms.deadlines.read_one(
            enrollment.period, DeadlineName.THESIS, enrollment.round
        )
        due = f" Hạn nộp khóa luận là {show(deadline.due_at)}." if deadline.due_at else ""
        return f"Bạn chuyển sang đợt báo cáo 2.{due}"
