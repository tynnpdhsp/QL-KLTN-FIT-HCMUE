from __future__ import annotations

from collections.abc import Iterable, Sequence
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.clock import today
from app.business.council import CouncilMember, GradingCouncil
from app.business.errors import Invalid
from app.business.form import ApprovalForm, Minutes
from app.business.log import ActivityLog
from app.business.period import Enrollment, is_within
from app.business.printing import (
    print_committee,
    print_guides,
    print_score,
    print_student,
    show_score,
    spell,
)
from app.business.status import BallotDuty, FormStatus, Level
from app.business.user import User

if TYPE_CHECKING:
    from app.data.form import FormDB
    from app.data.user import UserDB

TENTH = Decimal("0.1")
MAX_SCORE = 10
MAX_BALLOTS = 99


class BallotMinutes(Minutes, ApprovalForm):
    __tablename__ = "Biên bản kiểm phiếu"

    CODE = "Mẫu 7.1"
    NAME = "Biên bản kiểm phiếu"
    TITLE = "Biên bản kiểm phiếu hội đồng chấm khóa luận tốt nghiệp"
    TEMPLATE = "mau_7_1.docx"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(ApprovalForm.id), primary_key=True)
    issued: Mapped[int | None] = mapped_column("số phiếu đã phát")
    unused: Mapped[int | None] = mapped_column("số phiếu không dùng")
    valid_count: Mapped[int | None] = mapped_column("số phiếu hợp lệ")
    invalid_count: Mapped[int | None] = mapped_column("số phiếu không hợp lệ")
    average: Mapped[Decimal | None] = mapped_column("điểm trung bình", Numeric(3, 1))
    council_id: Mapped[int] = mapped_column("mã hội đồng chấm", ForeignKey(GradingCouncil.id))
    council: Mapped[GradingCouncil] = relationship()
    ballots: Mapped[list[Ballot]] = relationship(
        back_populates="minutes", order_by="Ballot.id", cascade="all, delete-orphan"
    )

    __mapper_args__ = {"polymorphic_identity": "ballot_minutes"}

    @staticmethod
    def blank(council: GradingCouncil, secretary: User) -> BallotMinutes:
        return BallotMinutes(
            created_on=today(), status=FormStatus.DRAFT, author=secretary, council=council
        )

    @staticmethod
    def open(forms: FormDB, council: GradingCouncil, secretary: User) -> BallotMinutes:
        council.period.check_open()
        form = forms.find_ballot_minutes(council)
        if form is None:
            form = BallotMinutes.blank(council, secretary)
            if not forms.add(form):
                form = forms.find_ballot_minutes(council)
        forms.lock(form)
        return form

    @property
    def enrollment(self) -> Enrollment:
        return self.council.thesis.enrollment

    @property
    def page(self) -> str:
        return f"/ballots/{self.council_id}"

    def members(self) -> Sequence[CouncilMember]:
        return self.council.members

    def levels(self) -> list[Level]:
        return [Level.BALLOT_HEAD]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        return self.council.committee(BallotDuty.HEAD)

    def write(
        self,
        forms: FormDB,
        secretary: User,
        issued: int | None,
        unused: int | None,
        ballots: Iterable[Ballot],
    ) -> None:
        self.check_editable()
        for number in (issued, unused):
            if number is not None and not is_within(number, 0, MAX_BALLOTS):
                raise Invalid(f"Số phiếu phải từ 0 đến {MAX_BALLOTS}.")
        given = {item.member_id: item for item in ballots}
        if given.keys() != {member.id for member in self.members()}:
            raise Invalid("Biên bản phải có đủ phiếu của các thành viên hội đồng.")
        self.author, self.issued, self.unused = secretary, issued, unused
        for member in self.members():
            given[member.id].check_score()
            self.keep(forms, member, given[member.id])
        self.valid_count = self.count_ballots(True)
        self.invalid_count = self.count_ballots(False)
        self.average = self.calculate_average()

    def keep(self, forms: FormDB, member: CouncilMember, given: Ballot) -> None:
        ballot = next((item for item in self.ballots if item.member_id == member.id), None)
        if ballot is None:
            self.ballots.append(Ballot(member=member, score=given.score, valid=given.valid))
            return
        old, new = ballot.result, given.result
        ballot.score, ballot.valid = given.score, given.valid
        if self.signatures and old != new:
            change = f"Phiếu của {member.lecturer.name}: từ {old} thành {new}"
            content = f"{self.CODE}. {self.label}. {change}"
            ActivityLog.write(forms.logs, self.author, "Đổi điểm chấm", content)

    def scores(self) -> list[Decimal]:
        return [item.score for item in self.ballots if item.valid and item.score is not None]

    def count_ballots(self, valid: bool) -> int:
        return len(self.scores()) if valid else sum(not item.valid for item in self.ballots)

    def calculate_average(self) -> Decimal | None:
        scores = self.scores()
        return (sum(scores) / len(scores)).quantize(TENTH, ROUND_HALF_UP) if scores else None

    def check_content(self, forms: FormDB) -> None:
        if any(item.valid and item.score is None for item in self.ballots) or not self.ballots:
            raise Invalid("Hãy nhập điểm hoặc ghi phiếu không hợp lệ.")
        if not self.valid_count:
            raise Invalid("Biên bản cần ít nhất một phiếu hợp lệ.")
        if self.issued is None or self.unused is None:
            raise Invalid("Hãy nhập số phiếu đã phát và số phiếu không dùng.")
        if self.issued < self.valid_count:
            raise Invalid("Số phiếu đã phát không được ít hơn số phiếu hợp lệ.")

    def printed(self) -> dict[str, object]:
        secretary, head = self.current_signatures()
        ballots = {item.member_id: item for item in self.ballots}
        return {
            "student": print_student(self.enrollment.student),
            "topic": self.chosen_topic.title,
            "guide": print_guides(self.guides().values()),
            "meeting": print_committee(self.council),
            "issued": self.issued,
            "unused": self.unused,
            "valid": self.valid_count,
            "invalid": self.invalid_count,
            "ballots": [print_score(ballots[member.id].score) for member in self.members()],
            "average": print_score(self.average),
            "signed": {"day": spell(secretary.signed_at.date()), "signature": secretary.image},
            "head": {"name": head.person.name, "signature": head.image},
        }


class Ballot(Base):
    __tablename__ = "Phiếu chấm"

    id: Mapped[int] = mapped_column("mã phiếu chấm", primary_key=True)
    score: Mapped[Decimal | None] = mapped_column("điểm", Numeric(3, 1))
    valid: Mapped[bool] = mapped_column("tính hợp lệ")
    minutes_id: Mapped[int] = mapped_column("mã biên bản kiểm phiếu", ForeignKey(BallotMinutes.id))
    member_id: Mapped[int] = mapped_column("mã thành viên hội đồng", ForeignKey(CouncilMember.id))
    minutes: Mapped[BallotMinutes] = relationship(back_populates="ballots")
    member: Mapped[CouncilMember] = relationship()

    @property
    def result(self) -> str:
        if not self.valid:
            return "không hợp lệ"
        return "chưa có điểm" if self.score is None else show_score(self.score)

    def check_score(self) -> None:
        if not self.valid:
            self.score = None
        elif self.score is not None and not (
            0 <= self.score <= MAX_SCORE and self.score == self.score.quantize(TENTH)
        ):
            raise Invalid("Điểm phải từ 0 đến 10, tối đa một chữ số thập phân.")
