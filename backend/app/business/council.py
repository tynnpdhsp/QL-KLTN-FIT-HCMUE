from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.business.base import Base, kind_of
from app.business.clock import now
from app.business.errors import Forbidden, Invalid, Refused
from app.business.log import ActivityLog, Email
from app.business.period import Enrollment, Period, show
from app.business.status import BallotDuty, Duty, FormStatus, RoleName
from app.business.text import need
from app.business.thesis import Thesis
from app.business.user import Lecturer, User

if TYPE_CHECKING:
    from app.business.outline import Outline
    from app.data.council import CouncilDB
    from app.data.form import FormDB

KINDS = {"Hội đồng thông qua đề cương": "outline", "Hội đồng chấm": "grading"}
DUTIES = list(Duty)
MIN_MEMBERS = 3


@dataclass(frozen=True)
class Seat:
    lecturer: Lecturer
    duty: Duty


def name_seats(seats: Iterable[Seat | CouncilMember]) -> str:
    return ", ".join(f"{seat.duty} {seat.lecturer.name}" for seat in seats)


class Council(Base):
    __tablename__ = "Hội đồng"

    NAME = ""
    WORK = ""

    id: Mapped[int] = mapped_column("mã hội đồng", primary_key=True)
    meets_at: Mapped[datetime | None] = mapped_column("thời gian họp")
    place: Mapped[str | None] = mapped_column("địa điểm họp", String(255))
    period_id: Mapped[int] = mapped_column("mã đợt khóa luận", ForeignKey(Period.id))
    kind = column_property(kind_of("mã hội đồng", id, KINDS, "council"))
    period: Mapped[Period] = relationship()
    members: Mapped[list[CouncilMember]] = relationship(
        back_populates="council", order_by="CouncilMember.id", cascade="all, delete-orphan"
    )

    __mapper_args__ = {"polymorphic_on": "kind", "polymorphic_identity": "council"}

    def seated(self) -> list[CouncilMember]:
        return sorted(self.members, key=lambda item: (DUTIES.index(Duty(item.duty)), item.id))

    def duty_of(self, user: User) -> str | None:
        return next((item.duty for item in self.members if item.lecturer_id == user.id), None)

    def has_met(self) -> bool:
        return self.meets_at is not None and now() >= self.meets_at

    def is_upcoming(self) -> bool:
        return self.meets_at is not None and not self.has_met()

    def cases(self) -> Sequence[Enrollment]:
        raise NotImplementedError

    def check_schedule(self, meets_at: datetime) -> None:
        pass

    def schedule(self, councils: CouncilDB, meets_at: datetime | None, place: str | None) -> None:
        self.period.check_open()
        councils.lock(self)
        if meets_at is None:
            raise Invalid("Hãy nhập thời gian họp.")
        place = need(place, "địa điểm họp", 255)
        if (meets_at, place) == (self.meets_at, self.place):
            return
        self.check_schedule(meets_at)
        old = f"{show(self.meets_at)}, {self.place}" if self.is_upcoming() else None
        self.meets_at, self.place = meets_at, place
        councils.update(self)
        self.announce(councils, self.members, self.cases(), old)

    def announce(
        self,
        councils: CouncilDB,
        members: Iterable[CouncilMember],
        cases: Iterable[Enrollment],
        old: str | None = None,
    ) -> None:
        if not self.is_upcoming():
            return
        name = self.NAME.lower()
        subject, news = f"Lịch họp {name}", f"{self.NAME} họp lúc {show(self.meets_at)}"
        if old:
            subject = f"Đổi lịch họp {name}"
            news = f"Khoa đổi lịch họp {name} từ {old} thành {show(self.meets_at)}"
        for person, reasons in self.audience(members, cases).items():
            text = " ".join([f"{news}, {self.place}.", *reasons])
            Email.tell(councils.emails, person, subject, text, "/meetings")

    def audience(
        self, members: Iterable[CouncilMember], cases: Iterable[Enrollment]
    ) -> Mapping[User, list[str]]:
        reasons: dict[User, list[str]] = {}
        guided: dict[User, list[str]] = {}
        for member in members:
            reasons[member.lecturer] = [f"Bạn là {member.duty} của hội đồng."]
        for case in cases:
            reasons.setdefault(case.student, []).append(f"Hội đồng {self.WORK} của bạn.")
            for guide in case.supervisors:
                guided.setdefault(guide.lecturer, []).append(case.student.name)
        for guide, names in guided.items():
            students = ", ".join(names)
            reasons.setdefault(guide, []).append(
                f"Hội đồng {self.WORK} của SV bạn hướng dẫn: {students}."
            )
        return reasons


class OutlineCouncil(Council):
    __tablename__ = "Hội đồng thông qua đề cương"

    NAME = "Hội đồng thông qua đề cương"
    WORK = "xét đề cương"

    id: Mapped[int] = mapped_column("mã hội đồng", ForeignKey(Council.id), primary_key=True)
    outlines: Mapped[list[Outline]] = relationship("Outline", viewonly=True, order_by="Outline.id")

    __mapper_args__ = {"polymorphic_identity": "outline"}

    @staticmethod
    def search(councils: CouncilDB, period: Period) -> Sequence[OutlineCouncil]:
        return councils.read_outline_councils(period)

    @staticmethod
    def create(councils: CouncilDB, period: Period, seats: Sequence[Seat]) -> OutlineCouncil:
        period.check_open()
        council = OutlineCouncil(period=period)
        council.check_seats(seats)
        council.members = [CouncilMember(duty=seat.duty, lecturer=seat.lecturer) for seat in seats]
        councils.add(council)
        return council

    def check_seats(self, seats: Sequence[Seat]) -> None:
        duties = [seat.duty for seat in seats]
        if len({seat.lecturer.id for seat in seats}) < len(seats):
            raise Invalid("Mỗi GV chỉ được chọn một lần trong một hội đồng.")
        if duties.count(Duty.CHAIR) != 1 or duties.count(Duty.SECRETARY) != 1:
            raise Invalid("Hội đồng phải có đúng một Chủ tịch và một Thư ký.")
        if len(seats) < MIN_MEMBERS:
            raise Invalid("Hội đồng phải có ít nhất ba thành viên.")
        old = {member.lecturer_id for member in self.members}
        for seat in seats:
            is_usable = seat.lecturer.has_role(RoleName.LECTURER) and not seat.lecturer.is_locked()
            if seat.lecturer.id not in old and not is_usable:
                raise Invalid("GV này không còn dùng hệ thống nên không chọn được.")

    def arrange(self, councils: CouncilDB, editor: User, seats: Sequence[Seat]) -> None:
        self.period.check_open()
        councils.lock(self)
        if self.has_met():
            raise Refused("Hội đồng đã họp nên không sửa được thành viên.")
        self.check_seats(seats)
        before, old = name_seats(self.seated()), {item.lecturer_id: item for item in self.members}
        self.members = [
            old.get(seat.lecturer.id) or CouncilMember(lecturer=seat.lecturer) for seat in seats
        ]
        for member, seat in zip(self.members, seats, strict=True):
            member.duty = seat.duty
        councils.update(self)
        after = name_seats(self.seated())
        if before == after:
            return
        name = f"{self.NAME} {councils.number_of(self)}, năm học {self.period.year}"
        content = f"{name}: từ {before} thành {after}"
        ActivityLog.write(councils.logs, editor, "Đổi thành viên hội đồng", content)
        self.announce(councils, [item for item in self.members if item.lecturer_id not in old], [])

    def waiting_outlines(self) -> list[Outline]:
        return [item for item in self.outlines if not item.hearing.is_over]

    def cases(self) -> Sequence[Enrollment]:
        return [outline.enrollment for outline in self.waiting_outlines()]

    def check_schedule(self, meets_at: datetime) -> None:
        if not self.has_met() or meets_at <= now():
            return
        for outline in self.waiting_outlines():
            minutes = outline.hearing.minutes
            if minutes and minutes.status != FormStatus.DRAFT:
                name = outline.enrollment.student.name
                raise Refused(
                    f"Biên bản của {name} chưa được Chủ tịch đồng ý nên chưa đặt được buổi họp mới."
                )

    def assign(self, councils: CouncilDB, forms: FormDB, outlines: Iterable[Outline]) -> None:
        self.period.check_open()
        councils.lock(self)
        chosen = sorted(outlines, key=lambda item: item.id)
        if not chosen:
            raise Invalid("Hãy chọn ít nhất một đề cương.")
        for outline in chosen:
            forms.lock_outline(outline)
            name = outline.enrollment.student.name
            if outline.enrollment.period_id != self.period_id:
                raise Refused(f"Đề cương của {name} không thuộc đợt khóa luận của hội đồng.")
            if outline.status != FormStatus.DONE:
                raise Refused(f"Đề cương của {name} chưa được BCN Khoa đồng ý nên không gán được.")
            if outline.council is not None:
                raise Refused(f"Đề cương của {name} đã thuộc một hội đồng.")
            outline.council = self
            forms.update(outline)
        councils.refresh(self)
        self.announce(councils, [], [outline.enrollment for outline in chosen])

    def release(self, councils: CouncilDB, forms: FormDB, outline: Outline) -> None:
        self.period.check_open()
        councils.lock(self)
        forms.lock_outline(outline)
        if outline.council_id != self.id:
            raise Refused("Đề cương này không thuộc hội đồng.")
        if outline.hearing.is_heard():
            raise Refused("Hội đồng đã họp nên không gỡ được đề cương.")
        outline.council = None
        forms.update(outline)
        councils.refresh(self)


class GradingCouncil(Council):
    __tablename__ = "Hội đồng chấm"

    NAME = "Hội đồng chấm"
    WORK = "chấm khóa luận"

    id: Mapped[int] = mapped_column("mã hội đồng", ForeignKey(Council.id), primary_key=True)
    thesis_id: Mapped[int] = mapped_column("mã khóa luận", ForeignKey(Thesis.id))
    thesis: Mapped[Thesis] = relationship()

    __mapper_args__ = {"polymorphic_identity": "grading"}

    @staticmethod
    def search(councils: CouncilDB, period: Period, viewer: User) -> Sequence[GradingCouncil]:
        return councils.read_list(period, viewer)

    def cases(self) -> Sequence[Enrollment]:
        return [self.thesis.enrollment]

    def committee(self, duty: BallotDuty) -> list[Lecturer]:
        return [item.lecturer for item in self.members if item.ballot_duty == duty]

    def check_secretary(self, user: User) -> None:
        if user not in self.committee(BallotDuty.SECRETARY):
            raise Forbidden


class CouncilMember(Base):
    __tablename__ = "Thành viên hội đồng"

    id: Mapped[int] = mapped_column("mã thành viên hội đồng", primary_key=True)
    duty: Mapped[str] = mapped_column("nhiệm vụ", String(30))
    ballot_duty: Mapped[str | None] = mapped_column("nhiệm vụ trong ban kiểm phiếu", String(30))
    council_id: Mapped[int] = mapped_column("mã hội đồng", ForeignKey(Council.id))
    lecturer_id: Mapped[int] = mapped_column("mã GV", ForeignKey(Lecturer.id))
    council: Mapped[Council] = relationship(back_populates="members")
    lecturer: Mapped[Lecturer] = relationship()
