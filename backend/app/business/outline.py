from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.clock import today
from app.business.council import CouncilMember, OutlineCouncil
from app.business.errors import Forbidden, Invalid, Refused
from app.business.form import ApprovalForm, Minutes
from app.business.period import Enrollment, Period, is_within
from app.business.printing import print_guides, print_meeting, print_student, spell
from app.business.status import Conclusion, DeadlineName, Duty, FormStatus, Level, SupervisorRole
from app.business.user import User

if TYPE_CHECKING:
    from app.data.form import FormDB
    from app.data.user import UserDB

MAX_WEEKS = 52


class Outline(ApprovalForm):
    __tablename__ = "Đề cương"

    CODE = "Mẫu 2.1"
    NAME = "Đề cương"
    TITLE = "Đề cương khóa luận tốt nghiệp"
    TEMPLATE = "mau_2_1.docx"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(ApprovalForm.id), primary_key=True)
    docx: Mapped[str | None] = mapped_column("tệp .docx", String(500))
    pdf: Mapped[str | None] = mapped_column("tệp .pdf", String(500))
    revised_docx: Mapped[str | None] = mapped_column("tệp .docx đã chỉnh sửa", String(500))
    revised_pdf: Mapped[str | None] = mapped_column("tệp .pdf đã chỉnh sửa", String(500))
    weeks: Mapped[int | None] = mapped_column("số tuần thực hiện")
    enrollment_id: Mapped[int] = mapped_column("mã SV của đợt", ForeignKey(Enrollment.id))
    council_id: Mapped[int | None] = mapped_column("mã hội đồng", ForeignKey(OutlineCouncil.id))
    enrollment: Mapped[Enrollment] = relationship()
    council: Mapped[OutlineCouncil | None] = relationship()
    tasks: Mapped[list[PlannedTask]] = relationship(
        back_populates="outline", order_by="PlannedTask.id", cascade="all, delete-orphan"
    )

    __mapper_args__ = {"polymorphic_identity": "outline"}

    @staticmethod
    def search(forms: FormDB, period: Period, viewer: User) -> Sequence[Outline]:
        return forms.read_assigned(period, viewer)

    @staticmethod
    def is_allowed(enrollment: Enrollment) -> bool:
        registration = enrollment.registration
        return registration is not None and registration.status == FormStatus.DONE

    @staticmethod
    def blank(enrollment: Enrollment) -> Outline:
        return Outline(
            created_on=today(),
            status=FormStatus.DRAFT,
            author=enrollment.student,
            enrollment=enrollment,
        )

    @staticmethod
    def open(forms: FormDB, enrollment: Enrollment) -> Outline:
        if not Outline.is_allowed(enrollment):
            raise Refused("Bạn nộp đề cương sau khi phiếu đăng ký được BCN Khoa đồng ý.")
        form = forms.find_outline(enrollment)
        if form is None:
            form = Outline.blank(enrollment)
            if not forms.add(form):
                form = forms.find_outline(enrollment)
        forms.lock(form)
        return form

    @property
    def page(self) -> str:
        return "/outline"

    def plan(self, weeks: int | None, tasks: Iterable[PlannedTask]) -> None:
        self.check_editable()
        if weeks is not None and not is_within(weeks, 1, MAX_WEEKS):
            raise Invalid(f"Số tuần thực hiện phải từ 1 đến {MAX_WEEKS}.")
        self.weeks = weeks
        self.tasks = [item for item in tasks if item.week or item.task or item.note]

    def attach(self, docx: str | None, pdf: str | None) -> None:
        self.check_editable()
        self.docx, self.pdf = docx or self.docx, pdf or self.pdf

    def check_content(self, forms: FormDB) -> None:
        if forms.deadlines.read_one(self.enrollment.period, DeadlineName.OUTLINE).is_locked():
            raise Refused("Đã qua hạn nộp đề cương.")
        if not (self.docx and self.pdf):
            raise Invalid("Hãy tải lên đủ tệp .docx và tệp .pdf.")
        if self.weeks is None:
            raise Invalid("Hãy nhập số tuần thực hiện.")
        if not self.tasks:
            raise Invalid("Hãy nhập ít nhất một công việc dự kiến.")
        if not all(item.week and item.task for item in self.tasks):
            raise Invalid("Hãy nhập đủ tuần và công việc ở mỗi dòng.")

    def check_secretary(self, user: User) -> None:
        members = self.council.members if self.council else []
        if user not in [item.lecturer for item in members if item.duty == Duty.SECRETARY]:
            raise Forbidden

    def printed(self) -> dict[str, object]:
        return {**super().printed(), "weeks": self.weeks, "tasks": self.tasks}

    def levels(self) -> list[Level]:
        second = [Level.SECOND_SUPERVISOR] if self.supervisors(SupervisorRole.SECOND) else []
        return [Level.MAIN_SUPERVISOR, *second, Level.DEPARTMENT, Level.DEAN]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        if level == Level.MAIN_SUPERVISOR:
            return self.supervisors(SupervisorRole.MAIN)
        if level == Level.SECOND_SUPERVISOR:
            return self.supervisors(SupervisorRole.SECOND)
        return super().approvers(level, users)

    def supervisors(self, role: SupervisorRole) -> list[User]:
        return [item.lecturer for item in self.enrollment.supervisors if item.role == role]

    def concerns(self, user: User) -> bool:
        members = self.council.members if self.council else []
        return super().concerns(user) or user in [member.lecturer for member in members]

    def files(self) -> dict[str, tuple[str, str]]:
        name = f"De_cuong_{self.enrollment.student.code}"
        parts = {"docx": self.docx, "pdf": self.pdf}
        return {kind: (key, name) for kind, key in parts.items() if key} | super().files()


class PlannedTask(Base):
    __tablename__ = "Công việc dự kiến"

    id: Mapped[int] = mapped_column("mã công việc", primary_key=True)
    week: Mapped[str] = mapped_column("tuần", String(20))
    task: Mapped[str] = mapped_column("công việc")
    note: Mapped[str | None] = mapped_column("ghi chú")
    outline_id: Mapped[int] = mapped_column("mã đề cương", ForeignKey(Outline.id))
    outline: Mapped[Outline] = relationship(back_populates="tasks")


class OutlineMinutes(Minutes, ApprovalForm):
    __tablename__ = "Biên bản thông qua đề cương"

    CODE = "Mẫu 2.3"
    NAME = "Biên bản thông qua đề cương"
    TITLE = "Biên bản thông qua đề cương khóa luận tốt nghiệp"
    TEMPLATE = "mau_2_3.docx"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(ApprovalForm.id), primary_key=True)
    progress: Mapped[str | None] = mapped_column("tiến trình họp")
    title_opinion: Mapped[str | None] = mapped_column("kết luận về tên đề tài")
    content_opinion: Mapped[str | None] = mapped_column("kết luận về nội dung")
    conclusion: Mapped[str | None] = mapped_column("kết luận", String(100))
    allow_resubmit: Mapped[bool | None] = mapped_column("cho nộp lại")
    outline_id: Mapped[int] = mapped_column("mã đề cương", ForeignKey(Outline.id))
    outline: Mapped[Outline] = relationship(foreign_keys=[outline_id])

    __mapper_args__ = {
        "polymorphic_identity": "outline_minutes",
        "inherit_condition": id == ApprovalForm.id,
    }

    @staticmethod
    def blank(outline: Outline, secretary: User) -> OutlineMinutes:
        return OutlineMinutes(
            created_on=today(), status=FormStatus.DRAFT, author=secretary, outline=outline
        )

    @staticmethod
    def open(forms: FormDB, outline: Outline, secretary: User) -> OutlineMinutes:
        outline.enrollment.period.check_open()
        forms.lock(outline)
        form = forms.find_minutes(outline)
        if form is None:
            form = OutlineMinutes.blank(outline, secretary)
            forms.add(form)
        forms.lock(form)
        return form

    @property
    def enrollment(self) -> Enrollment:
        return self.outline.enrollment

    @property
    def page(self) -> str:
        return f"/outline-minutes/{self.outline_id}"

    def members(self) -> Sequence[CouncilMember]:
        return self.outline.council.members if self.outline.council else []

    def write(
        self,
        secretary: User,
        progress: str,
        title_opinion: str,
        content_opinion: str,
        conclusion: Conclusion | None,
        allow_resubmit: bool | None,
    ) -> None:
        self.check_editable()
        self.author = secretary
        self.progress = progress.strip()
        self.title_opinion = title_opinion.strip()
        self.content_opinion = content_opinion.strip()
        self.conclusion = conclusion
        self.allow_resubmit = allow_resubmit if conclusion == Conclusion.FAILED else None

    def check_content(self, forms: FormDB) -> None:
        parts = (self.progress, self.title_opinion, self.content_opinion, self.conclusion)
        if not all(parts):
            raise Invalid("Hãy nhập đủ các mục của biên bản.")
        if self.conclusion == Conclusion.FAILED and self.allow_resubmit is None:
            raise Invalid("Hãy chọn có cho SV nộp lại đề cương hay không.")

    def printed(self) -> dict[str, object]:
        secretary, chair = self.current_signatures()
        return {
            "student": print_student(self.enrollment.student),
            "topic": self.chosen_topic.title,
            "guide": print_guides(self.guides().values()),
            "meeting": print_meeting(self.outline.council),
            "progress": (self.progress or "").splitlines(),
            "title_opinion": self.title_opinion,
            "content_opinion": self.content_opinion,
            "conclusion": self.conclusion,
            "signed": {"day": spell(secretary.signed_at.date()), "signature": secretary.image},
            "chair": {"name": chair.person.name, "signature": chair.image},
        }

    def complete(self, forms: FormDB) -> None:
        super().complete(forms)
        enrollment = self.enrollment
        if self.conclusion in (Conclusion.PASSED, Conclusion.PASSED_WITH_CHANGES):
            enrollment.round = enrollment.period.rounds[0]
        subject = "Kết luận của hội đồng thông qua đề cương"
        text = f"Hội đồng kết luận: {self.conclusion}."
        if self.conclusion == Conclusion.FAILED:
            choice = "cho" if self.allow_resubmit else "không cho"
            text += f" Hội đồng {choice} bạn sửa và nộp lại đề cương."
        self.mail(forms, enrollment.student, subject, text, "/outline")

    def levels(self) -> list[Level]:
        return [Level.COUNCIL_CHAIR]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        return [member.lecturer for member in self.members() if member.duty == Duty.CHAIR]
