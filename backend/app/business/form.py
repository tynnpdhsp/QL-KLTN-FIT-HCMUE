from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.business.base import Base, kind_of
from app.business.clock import now
from app.business.errors import Invalid, Refused
from app.business.log import ActivityLog, Email
from app.business.printing import (
    describe,
    describe_meeting,
    print_guides,
    print_student,
    spell,
)
from app.business.status import (
    WAITING_PREFIX,
    ApprovalResult,
    DeadlineName,
    FormStatus,
    Level,
    RoleName,
    SupervisorRole,
    waiting,
)
from app.business.user import Lecturer, User
from app.infrastructure import documents, storage

if TYPE_CHECKING:
    from app.business.council import Council, CouncilMember
    from app.business.period import Deadline, Enrollment, Period
    from app.business.topic import Topic
    from app.data.form import FormDB
    from app.data.user import UserDB

KINDS = {
    "registrations": "registration",
    "topic_changes": "topic_change",
    "extension_requests": "extension_request",
    "outlines": "outline",
    "outline_minutes": "outline_minutes",
    "ballot_minutes": "ballot_minutes",
}
REMARK_KINDS = {"outline_reviews": "outline_review"}


@dataclass(frozen=True)
class Opinion:
    agree: bool
    comment: str | None = None
    signature: str | None = None
    capable: bool = False
    invited: Lecturer | None = None


class Form(Base):
    __tablename__ = "forms"

    CODE = ""
    NAME = ""
    TITLE = ""
    TEMPLATE = ""

    id: Mapped[int] = mapped_column(primary_key=True)
    created_on: Mapped[date]
    status: Mapped[str] = mapped_column(String(30))
    completed_file: Mapped[str | None] = mapped_column(String(500))
    author_id: Mapped[int] = mapped_column(ForeignKey(User.id))
    kind = column_property(kind_of(id, KINDS | REMARK_KINDS, "form"))
    author: Mapped[User] = relationship()
    signatures: Mapped[list[Signature]] = relationship(
        back_populates="form", order_by="Signature.signed_at"
    )

    __mapper_args__ = {"polymorphic_on": "kind", "polymorphic_identity": "form"}

    if TYPE_CHECKING:
        enrollment: Enrollment

    @property
    def label(self) -> str:
        return f"{self.NAME} của {self.enrollment.student.name}"

    @property
    def chosen_topic(self) -> Topic:
        return self.enrollment.registration.topic

    @property
    def submitted_at(self) -> datetime | None:
        times = [item.signed_at for item in self.signatures if item.person_id == self.author_id]
        return max(times, default=None)

    def is_editable(self) -> bool:
        return self.status in (FormStatus.DRAFT, FormStatus.REJECTED)

    def check_editable(self) -> None:
        if not self.is_editable():
            raise Refused("Biểu mẫu này đã được gửi.")

    def levels(self) -> list[Level]:
        return []

    def guides(self) -> dict[SupervisorRole, Lecturer]:
        return {SupervisorRole(item.role): item.lecturer for item in self.enrollment.supervisors}

    def members(self) -> Sequence[CouncilMember]:
        return []

    def people(self) -> list[User]:
        return [member.lecturer for member in self.members()]

    def own_facts(self) -> dict[str, object]:
        return {}

    def facts(self) -> dict[str, object]:
        kept = storage.read_facts(self.completed_file) if self.completed_file else None
        return kept or describe(self)

    def visible_to(self, user: User) -> bool:
        is_author = user.id == self.author_id
        return is_author or (self.status != FormStatus.DRAFT and self.concerns(user))

    def concerns(self, user: User) -> bool:
        return (
            user.has_role(RoleName.ADMIN, RoleName.DEAN)
            or user in self.guides().values()
            or self.is_headed_by(user)
        )

    def is_headed_by(self, user: User) -> bool:
        heads = user.has_role(RoleName.DEPARTMENT) and isinstance(user, Lecturer)
        return heads and user.department_id == self.chosen_topic.department_id

    def current_signatures(self) -> list[Signature]:
        own = [item for item in self.signatures if item.person_id == self.author_id]
        return sorted(own, key=lambda item: item.id)[-1:]

    def files(self) -> dict[str, tuple[str, str]]:
        if self.completed_file is None:
            return {}
        name = f"{Path(self.TEMPLATE).stem.capitalize()}_{self.enrollment.student.code}"
        return {"completed": (self.completed_file, name)}

    def check_content(self, forms: FormDB) -> None:
        raise NotImplementedError

    def sign(self, forms: FormDB, person: User, image: str | None) -> None:
        if not image:
            raise Invalid("Hãy ký trước khi gửi.")
        key = storage.save_signature(image)
        forms.add_signature(self, Signature(image=key, signed_at=now(), person=person))

    def sign_own(self, forms: FormDB, image: str | None) -> None:
        self.sign(forms, self.author, image)
        ActivityLog.write(forms.logs, self.author, "Ký biểu mẫu", f"{self.CODE}. {self.label}")

    def complete(self, forms: FormDB) -> None:
        self.status = FormStatus.DONE
        self.keep_print()

    def keep_print(self) -> None:
        data = documents.render(self.TEMPLATE, self.printed())
        self.completed_file = storage.save_bytes(data, "docx")
        storage.keep_facts(self.completed_file, describe(self))

    def printed(self) -> dict[str, object]:
        raise NotImplementedError


class ApprovalForm(Form):
    __tablename__ = "approval_forms"

    DEADLINE: ClassVar[DeadlineName | None] = None
    LATE = ""

    id: Mapped[int] = mapped_column(ForeignKey(Form.id), primary_key=True)
    approval_kind = column_property(kind_of(id, KINDS, "approval_form"))
    approvals: Mapped[list[Approval]] = relationship(back_populates="form", order_by="Approval.at")

    __mapper_args__ = {"polymorphic_on": "approval_kind", "polymorphic_identity": "approval_form"}

    @staticmethod
    def search(forms: FormDB, period: Period, viewer: User) -> Sequence[ApprovalForm]:
        return forms.read_waiting(period, viewer)

    @property
    def page(self) -> str:
        raise NotImplementedError

    @property
    def waiting_level(self) -> Level | None:
        if not self.status.startswith(WAITING_PREFIX):
            return None
        return Level(self.status.removeprefix(WAITING_PREFIX))

    @property
    def waiting_since(self) -> datetime | None:
        if self.waiting_level is None:
            return None
        answers = self.answers()
        return answers[-1].at if answers else self.submitted_at

    def people(self) -> list[User]:
        return [item.person for item in self.approvals] + super().people()

    def note_of(self, level: Level) -> str | None:
        return None

    def news_for(self, level: Level) -> str:
        return ""

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        if level == Level.DEPARTMENT:
            return users.read_heads(self.chosen_topic.department)
        if level == Level.DEAN:
            return users.read_by_role(RoleName.DEAN)
        raise NotImplementedError

    def is_approver(self, level: Level, user: User, users: UserDB) -> bool:
        if level == Level.DEPARTMENT:
            return self.is_headed_by(user)
        if level == Level.DEAN:
            return user.has_role(RoleName.DEAN)
        return user in self.approvers(level, users)

    def waits_for(self, user: User, users: UserDB) -> bool:
        level = self.waiting_level
        return level is not None and self.is_approver(level, user, users)

    def answer_for(self, user: User, users: UserDB) -> Approval | None:
        """Lần xác nhận gần nhất của người này, hoặc của người khác ở cấp người này đang giữ."""
        own = [item for item in self.approvals if item.person_id == user.id]
        passed = zip(self.levels(), self.current_approvals(), strict=False)
        held = [item for level, item in passed if self.is_approver(level, user, users)]
        return max([*own, *held], key=lambda item: item.id, default=None)

    def deadline(self, forms: FormDB) -> Deadline | None:
        if self.DEADLINE is None:
            return None
        return forms.deadlines.read_one(self.enrollment.period, self.DEADLINE)

    def is_late(self, forms: FormDB) -> bool:
        deadline = self.deadline(forms)
        return deadline is not None and deadline.is_locked()

    def check_deadline(self, forms: FormDB) -> None:
        if self.is_late(forms):
            raise Refused(f"{self.LATE}.")

    def is_withdrawn(self) -> bool:
        return self.status == FormStatus.DRAFT and self.submitted_at is not None

    def answers(self) -> list[Approval]:
        signers = [item.person_id for item in sorted(self.signatures, key=lambda item: item.id)]
        count = signers[::-1].index(self.author_id) if self.author_id in signers else 0
        made = sorted(self.approvals, key=lambda item: item.id)
        return made[len(made) - count :]

    def current_approvals(self) -> list[Approval]:
        made = sorted(self.approvals, key=lambda item: item.id)
        latest = {item.level: item for item in made}
        if self.waiting_level:
            count = self.levels().index(self.waiting_level)
        elif self.status == FormStatus.REJECTED:
            count = made[-1].level
        else:
            count = len(self.levels()) if self.status == FormStatus.DONE else 0
        return [latest[number] for number in range(1, count + 1)]

    def current_signatures(self) -> list[Signature]:
        made = sorted(self.signatures, key=lambda item: item.id)
        return super().current_signatures() + made[len(made) - len(self.current_approvals()) :]

    def opinions(self, *levels: Level) -> list[dict[str, str]]:
        given = zip(
            self.levels(), self.current_approvals(), self.current_signatures()[1:], strict=True
        )
        return [
            {
                "comment": "\n".join(
                    filter(None, (approval.comment or "Đồng ý.", self.note_of(level)))
                ),
                "signature": signature.image,
                "name": approval.person.name,
            }
            for level, approval, signature in given
            if level in levels
        ]

    def printed(self) -> dict[str, object]:
        signed = self.current_signatures()[0]
        return {
            "student": print_student(self.enrollment.student),
            "topic": self.chosen_topic.title,
            "guide": print_guides(self.guides().values()),
            "signed": {"day": spell(signed.signed_at.date()), "signature": signed.image},
            "guides": self.opinions(Level.MAIN_SUPERVISOR, Level.SECOND_SUPERVISOR),
            "department": self.opinions(Level.DEPARTMENT),
            "dean": self.opinions(Level.DEAN),
        }

    def submit(self, forms: FormDB, signature: str | None) -> None:
        forms.lock(self)
        self.check_editable()
        self.check_content(forms)
        self.sign_own(forms, signature)
        self.wait_for(forms, self.levels()[0])
        forms.update(self)

    def withdraw_refusal(self, forms: FormDB) -> str | None:
        if self.waiting_level is None:
            return "Biểu mẫu này không còn chờ xác nhận."
        if self.answers():
            return f"{self.levels()[0]} đã cho ý kiến nên không rút được."
        return f"{self.LATE} nên không rút được." if self.is_late(forms) else None

    def withdraw(self, forms: FormDB) -> None:
        forms.lock(self)
        refusal = self.withdraw_refusal(forms)
        if refusal:
            raise Refused(refusal)
        self.status = FormStatus.DRAFT
        ActivityLog.write(forms.logs, self.author, "Rút biểu mẫu", f"{self.CODE}. {self.label}")
        forms.update(self)

    def confirm(self, forms: FormDB, person: User, opinion: Opinion) -> None:
        self.enrollment.period.check_open()
        forms.lock(self)
        level = self.waiting_level
        if level is None or not self.waits_for(person, forms.users):
            raise Refused("Biểu mẫu này không còn chờ bạn xác nhận.")
        comment = (opinion.comment or "").strip() or None
        if not opinion.agree and comment is None:
            raise Invalid("Hãy nhập ý kiến khi không đồng ý.")
        self.consider(level, opinion)
        self.sign(forms, person, opinion.signature)
        approval = Approval(
            level=self.levels().index(level) + 1,
            result=ApprovalResult.AGREED if opinion.agree else ApprovalResult.REJECTED,
            comment=comment,
            at=now(),
            person=person,
        )
        forms.add_approval(self, approval)
        parts = (f"{level}: {approval.result}.", approval.opinion, self.note_of(level))
        content = " ".join(filter(None, (f"{self.CODE}. {self.label}.", *parts)))
        ActivityLog.write(forms.logs, person, "Xác nhận biểu mẫu", content)
        if opinion.agree:
            self.pass_on(forms, level, person)
        else:
            self.send_back(forms, level)
        forms.update(self)
        self.tell_author(forms, level, approval)

    def consider(self, level: Level, opinion: Opinion) -> None:
        pass

    def pass_on(self, forms: FormDB, level: Level, person: User) -> None:
        following = self.levels()[self.levels().index(level) + 1 :]
        if following:
            self.wait_for(forms, following[0])
        else:
            self.complete(forms)

    def send_back(self, forms: FormDB, level: Level) -> None:
        self.status = FormStatus.REJECTED

    def wait_for(self, forms: FormDB, level: Level) -> None:
        self.status = waiting(level)
        student = self.enrollment.student
        text = (
            f"{self.news_for(level)}{self.NAME} của SV {student.name}, {student.code}, "
            f"đang chờ xác nhận ở cấp {level}. Đề tài: {self.chosen_topic.title}."
        )
        for person in self.approvers(level, forms.users):
            subject = f"Biểu mẫu chờ xác nhận: {self.label}"
            self.mail(forms, person, subject, text, f"/approvals/{self.id}")

    def next_step(self, forms: FormDB, approval: Approval) -> str:
        if self.status == FormStatus.DONE:
            return "Biểu mẫu đã hoàn thành."
        if self.status == FormStatus.REJECTED:
            return "Bạn sửa rồi gửi lại."
        if approval.result == ApprovalResult.REJECTED:
            return f"Biểu mẫu trở lại {self.waiting_level}, bạn không phải gửi lại."
        return f"Cấp tiếp theo là {self.waiting_level}."

    def tell_author(self, forms: FormDB, level: Level, approval: Approval) -> None:
        result, step = approval.result.lower(), self.next_step(forms, approval)
        text = f"{level} {result} với {self.NAME.lower()} của bạn. {step}\n{approval.opinion}"
        self.mail(forms, self.author, f"{self.NAME}: {level} {result}", text.strip(), self.page)

    @staticmethod
    def mail(forms: FormDB, person: User, subject: str, text: str, page: str) -> None:
        Email.tell(forms.emails, person, subject, text, page)


class Guided:
    """Biểu mẫu SV lập khi đã có GVHD: các GVHD cho ý kiến trước, rồi tới các cấp ở AFTER."""

    AFTER: ClassVar[tuple[Level, ...]] = (Level.DEPARTMENT, Level.DEAN)

    def levels(self) -> list[Level]:
        return [*(Level(role) for role in self.guides()), *self.AFTER]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        guides = [guide for role, guide in self.guides().items() if role == level]
        return guides or super().approvers(level, users)


class Minutes:
    if TYPE_CHECKING:
        council: Council | None

    def withdraw_refusal(self, forms: FormDB) -> str | None:
        return "Biên bản đã gửi thì không rút về được."

    def members(self) -> Sequence[CouncilMember]:
        return self.council.members if self.council else []

    def own_facts(self) -> dict[str, object]:
        return {"meeting": describe_meeting(self.council)}

    def concerns(self, user: User) -> bool:
        kept = [seat["id"] for seat in self.facts()["meeting"]["members"]]
        return (
            user.has_role(RoleName.ADMIN)
            or user in self.guides().values()
            or user.id in [*kept, *(member.lecturer_id for member in self.members())]
        )

    def tell_author(self, forms: FormDB, level: Level, approval: Approval) -> None:
        if approval.result == ApprovalResult.AGREED:
            return
        text = f"{level} không đồng ý với {self.label}. Bạn sửa rồi gửi lại.\n{approval.opinion}"
        self.mail(forms, self.author, f"{self.NAME}: không được đồng ý", text, self.page)


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[int]
    result: Mapped[str] = mapped_column(String(20))
    comment: Mapped[str | None]
    at: Mapped[datetime]
    form_id: Mapped[int] = mapped_column(ForeignKey(ApprovalForm.id))
    person_id: Mapped[int] = mapped_column(ForeignKey(User.id))
    form: Mapped[ApprovalForm] = relationship(back_populates="approvals")
    person: Mapped[User] = relationship()

    @property
    def opinion(self) -> str:
        return f"Ý kiến: {self.comment}" if self.comment else ""


class Signature(Base):
    __tablename__ = "signatures"

    id: Mapped[int] = mapped_column(primary_key=True)
    image: Mapped[str] = mapped_column(String(500))
    signed_at: Mapped[datetime]
    form_id: Mapped[int] = mapped_column(ForeignKey(Form.id))
    person_id: Mapped[int] = mapped_column(ForeignKey(User.id))
    form: Mapped[Form] = relationship(back_populates="signatures")
    person: Mapped[User] = relationship()
