from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.clock import today
from app.business.errors import Invalid, Refused
from app.business.form import ApprovalForm
from app.business.period import Enrollment
from app.business.status import DeadlineName, FormStatus, Level, SupervisorRole, TopicStatus
from app.business.supervisor import Supervisor
from app.business.topic import Topic
from app.business.user import Lecturer, User

if TYPE_CHECKING:
    from app.data.form import FormDB
    from app.data.user import UserDB

TAKEN = "Bạn đã có phiếu đăng ký trong đợt này."


class Registration(ApprovalForm):
    __tablename__ = "Phiếu đăng ký đề tài"

    CODE = "Mẫu 1"
    NAME = "Phiếu đăng ký đề tài"
    TITLE = "Phiếu đăng ký đề tài khóa luận tốt nghiệp"
    TEMPLATE = "mau_1.docx"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(ApprovalForm.id), primary_key=True)
    transcript: Mapped[str | None] = mapped_column("tệp bảng điểm", String(500))
    capable: Mapped[bool | None] = mapped_column("xác nhận SV đủ năng lực")
    enrollment_id: Mapped[int] = mapped_column("mã SV của đợt", ForeignKey(Enrollment.id))
    topic_id: Mapped[int] = mapped_column("mã đề tài", ForeignKey(Topic.id))
    invited_lecturer_id: Mapped[int | None] = mapped_column(
        "mã GV được mời", ForeignKey(Lecturer.id)
    )
    enrollment: Mapped[Enrollment] = relationship()
    topic: Mapped[Topic] = relationship()
    invited_lecturer: Mapped[Lecturer | None] = relationship(foreign_keys=[invited_lecturer_id])

    __mapper_args__ = {
        "polymorphic_identity": "registration",
        "inherit_condition": id == ApprovalForm.id,
    }

    @staticmethod
    def create(forms: FormDB, enrollment: Enrollment, topic: Topic) -> Registration:
        if enrollment.registration is not None:
            raise Refused(TAKEN)
        form = Registration(
            created_on=today(),
            status=FormStatus.DRAFT,
            author=enrollment.student,
            enrollment=enrollment,
        )
        form.choose(forms, topic)
        if not forms.add(form):
            raise Refused(TAKEN)
        return form

    @property
    def page(self) -> str:
        return "/registration"

    @property
    def chosen_topic(self) -> Topic:
        return self.topic

    def choose(self, forms: FormDB, topic: Topic) -> None:
        self.check_editable()
        self.check_topic(forms, topic)
        self.topic = topic

    def attach(self, transcript: str) -> None:
        self.check_editable()
        self.transcript = transcript

    def check_topic(self, forms: FormDB, topic: Topic) -> None:
        if (
            topic.status != TopicStatus.APPROVED
            or topic.period_id != self.enrollment.period_id
            or topic.student_id not in (None, self.enrollment.student_id)
        ):
            raise Refused("Bạn không đăng ký được đề tài này.")
        if forms.topics.has_registration(topic):
            raise Refused("Đề tài này đã có SV đăng ký.")

    def check_content(self, forms: FormDB) -> None:
        period = self.enrollment.period
        if forms.deadlines.read_one(period, DeadlineName.REGISTRATION).is_locked():
            raise Refused("Đã qua hạn đăng ký đề tài.")
        if self.transcript is None:
            raise Invalid("Hãy tải lên bảng điểm trước khi gửi.")
        forms.topics.lock(self.topic)
        self.check_topic(forms, self.topic)

    def pass_on(self, forms: FormDB, level: Level, person: User) -> None:
        if level in (Level.MAIN_SUPERVISOR, Level.SECOND_SUPERVISOR):
            role = SupervisorRole(level)
            forms.supervisors.add(
                Supervisor(role=role, enrollment=self.enrollment, lecturer=person)
            )
        super().pass_on(forms, level, person)

    def send_back(self, forms: FormDB) -> None:
        super().send_back(forms)
        forms.supervisors.remove_all(self.enrollment)

    def guides(self) -> dict[SupervisorRole, Lecturer]:
        guides = {SupervisorRole.MAIN: self.topic.lecturer}
        if self.invited_lecturer:
            guides[SupervisorRole.SECOND] = self.invited_lecturer
        return guides

    def files(self) -> dict[str, tuple[str, str]]:
        if self.transcript is None:
            return super().files()
        name = f"Bang_diem_{self.enrollment.student.code}"
        return {"transcript": (self.transcript, name), **super().files()}

    def levels(self) -> list[Level]:
        invited = [Level.SECOND_SUPERVISOR] if self.invited_lecturer else []
        return [Level.MAIN_SUPERVISOR, *invited, Level.DEPARTMENT, Level.DEAN]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        if level == Level.MAIN_SUPERVISOR:
            return [self.topic.lecturer]
        if level == Level.SECOND_SUPERVISOR:
            return [self.invited_lecturer] if self.invited_lecturer else []
        return super().approvers(level, users)
