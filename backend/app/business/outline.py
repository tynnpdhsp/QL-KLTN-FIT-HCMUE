from __future__ import annotations

from bisect import bisect
from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.clock import today
from app.business.council import OutlineCouncil
from app.business.errors import Forbidden, Invalid, Refused
from app.business.form import ApprovalForm, Minutes, Opinion
from app.business.hearing import Hearing
from app.business.period import Enrollment, Period, is_within, show
from app.business.printing import print_guides, print_meeting, print_student, spell
from app.business.status import (
    Conclusion,
    DeadlineName,
    Duty,
    FormStatus,
    Level,
    RoleName,
    SupervisorRole,
)
from app.business.user import User

if TYPE_CHECKING:
    from app.business.review import OutlineReview
    from app.data.form import FormDB
    from app.data.user import UserDB

MAX_WEEKS = 52
BOTH_FILES = "Hãy tải lên đủ tệp .docx và tệp .pdf."


class Outline(ApprovalForm):
    __tablename__ = "Đề cương"

    CODE = "Mẫu 2.1"
    NAME = "Đề cương"
    TITLE = "Đề cương khóa luận tốt nghiệp"
    TEMPLATE = "mau_2_1.docx"
    DEADLINE = DeadlineName.OUTLINE
    LATE = "Đã qua hạn nộp đề cương"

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
    minutes: Mapped[list[OutlineMinutes]] = relationship(
        "OutlineMinutes",
        primaryjoin="Outline.id == OutlineMinutes.outline_id",
        foreign_keys="OutlineMinutes.outline_id",
        order_by="OutlineMinutes.id",
        viewonly=True,
    )
    reviews: Mapped[list[OutlineReview]] = relationship(
        "OutlineReview",
        primaryjoin="Outline.id == OutlineReview.outline_id",
        foreign_keys="OutlineReview.outline_id",
        order_by="OutlineReview.id",
        viewonly=True,
    )

    __mapper_args__ = {"polymorphic_identity": "outline"}

    @staticmethod
    def search(forms: FormDB, period: Period, viewer: User) -> Sequence[Outline]:
        return forms.read_assigned(period, viewer, Duty.SECRETARY)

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
        self.check_deadline(forms)
        if not (self.docx and self.pdf):
            raise Invalid(BOTH_FILES)
        if self.weeks is None:
            raise Invalid("Hãy nhập số tuần thực hiện.")
        if not self.tasks:
            raise Invalid("Hãy nhập ít nhất một công việc dự kiến.")
        if not all(item.week and item.task for item in self.tasks):
            raise Invalid("Hãy nhập đủ tuần và công việc ở mỗi dòng.")

    @property
    def hearings(self) -> list[Hearing]:
        starts = [form.id for form in self.minutes[1:]]
        written: list[list[OutlineReview]] = [[] for _ in range(len(starts) + 1)]
        for form in self.reviews:
            written[bisect(starts, form.id)].append(form)
        hearings, after = [], None
        for index, forms in enumerate(written):
            minutes = self.minutes[index] if self.minutes else None
            hearings.append(Hearing(self, index + 1, minutes, forms, after))
            after = hearings[-1].ended_at
        return hearings

    @property
    def hearing(self) -> Hearing:
        return self.hearings[-1]

    def hearings_for(self, user: User) -> list[Hearing]:
        inside = [*self.guides().values(), *self.holders()]
        if user in inside or user.has_role(RoleName.ADMIN):
            return self.hearings
        is_own = user.id == self.enrollment.student_id
        return [item for item in self.hearings if item.is_over] if is_own else []

    @property
    def stage(self) -> str:
        return self.hearing.stage if self.status == FormStatus.DONE else self.status

    def has_changes(self) -> bool:
        hearing = self.hearing
        return (
            hearing.conclusion == Conclusion.PASSED_WITH_CHANGES
            and self.revised_docx is not None
            and self.revised_docx not in hearing.source
        )

    def holders(self, *duties: Duty) -> list[User]:
        members = self.council.members if self.council else []
        return [item.lecturer for item in members if item.duty in (duties or Duty)]

    def check_secretary(self, user: User) -> None:
        if user not in self.holders(Duty.SECRETARY):
            raise Forbidden

    def check_member(self, user: User) -> None:
        if user not in self.holders():
            raise Forbidden

    def revision_refusal(self, forms: FormDB) -> str | None:
        hearing, period = self.hearing, self.enrollment.period
        if not hearing.is_over and hearing.number == 1:
            return "Hội đồng chưa kết luận về đề cương của bạn."
        if not hearing.is_over and hearing.has_begun():
            return "Hội đồng đã bắt đầu xét bản nộp lại nên không thay được."
        if hearing.conclusion == Conclusion.PASSED:
            return "Hội đồng đã thông qua đề cương nên bạn không phải nộp lại."
        if hearing.conclusion == Conclusion.FAILED and not hearing.can_resubmit:
            return "Hội đồng không cho nộp lại đề cương."
        is_late = forms.deadlines.read_one(period, DeadlineName.REVISED_OUTLINE).is_locked()
        return "Đã qua hạn nộp đề cương đã chỉnh sửa." if is_late else None

    def check_revisable(self, forms: FormDB) -> None:
        forms.lock_outline(self)
        refusal = self.revision_refusal(forms)
        if refusal:
            raise Refused(refusal)

    def revise(self, forms: FormDB, docx: str, pdf: str) -> None:
        self.revised_docx, self.revised_pdf = docx, pdf
        forms.update(self)
        if self.hearing.can_resubmit:
            [secretary] = self.holders(Duty.SECRETARY)
            forms.add_record(OutlineMinutes.blank(self, secretary))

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
        return super().concerns(user) or user in self.holders()

    def files(self) -> dict[str, tuple[str, str]]:
        code = self.enrollment.student.code
        versions = {"": ([self.docx, self.pdf], f"De_cuong_{code}")}
        for hearing in self.hearings[1:]:
            name = f"De_cuong_lan_{hearing.number}_{code}"
            versions[f"hearing_{hearing.number}_"] = (hearing.source, name)
        if self.has_changes():
            name = f"De_cuong_chinh_sua_{code}"
            versions["revised_"] = ([self.revised_docx, self.revised_pdf], name)
        parts = {
            f"{prefix}{kind}": (key, name)
            for prefix, (keys, name) in versions.items()
            for kind, key in zip(("docx", "pdf"), keys, strict=True)
            if key
        }
        return parts | super().files()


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
        forms.lock_outline(outline)
        form = outline.hearing.minutes
        if form is None:
            form = OutlineMinutes.blank(outline, secretary)
            forms.add_record(form)
        forms.lock(form)
        if form.is_foreign_draft(secretary):
            form.write(secretary)
        return form

    @property
    def enrollment(self) -> Enrollment:
        return self.outline.enrollment

    @property
    def hearing(self) -> Hearing:
        hearings = self.outline.hearings
        return next((item for item in hearings if item.minutes is self), hearings[-1])

    @property
    def council(self) -> OutlineCouncil | None:
        return self.outline.council

    @property
    def page(self) -> str:
        return f"/outline-minutes/{self.outline_id}"

    def own_facts(self) -> dict[str, object]:
        return {**super().own_facts(), "source": self.hearing.submission}

    def is_blank(self) -> bool:
        parts = (self.progress, self.title_opinion, self.content_opinion, self.conclusion)
        return not any(parts)

    def is_foreign_draft(self, secretary: User) -> bool:
        return self.status == FormStatus.DRAFT and self.author_id != secretary.id

    def concerns(self, user: User) -> bool:
        is_own = self.status == FormStatus.DONE and user.id == self.enrollment.student_id
        return is_own or super().concerns(user)

    def confirm(self, forms: FormDB, person: User, opinion: Opinion) -> None:
        forms.lock_outline(self.outline)
        super().confirm(forms, person, opinion)

    def write(
        self,
        secretary: User,
        progress: str = "",
        title_opinion: str = "",
        content_opinion: str = "",
        conclusion: Conclusion | None = None,
        allow_resubmit: bool | None = None,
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
        if self.hearing.meeting.at is None:
            raise Refused(
                "Lần xét này chưa có lịch họp. Hãy báo Quản trị đặt lịch rồi gửi biên bản."
            )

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
        what = "lại" if self.allow_resubmit else "bản đã chỉnh sửa"
        is_wanted = self.conclusion == Conclusion.PASSED_WITH_CHANGES or self.allow_resubmit
        deadline = forms.deadlines.read_one(enrollment.period, DeadlineName.REVISED_OUTLINE)
        if is_wanted and deadline.due_at:
            text += f" Hạn nộp {what} là {show(deadline.due_at)}."
        self.mail(forms, enrollment.student, subject, text, "/outline")

    def levels(self) -> list[Level]:
        return [Level.COUNCIL_CHAIR]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        return self.outline.holders(Duty.CHAIR)
