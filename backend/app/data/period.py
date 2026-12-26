from collections.abc import Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.business.clock import now
from app.business.council import CouncilMember, GradingCouncil
from app.business.errors import Missing, Refused
from app.business.period import Deadline, Enrollment, Period, Round
from app.business.registration import Registration
from app.business.remuneration import Remuneration
from app.business.status import DeadlineName
from app.business.supervisor import Supervisor
from app.business.thesis import Thesis
from app.business.user import Student, User


class PeriodDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read(self, period_id: int) -> Period:
        self.end_overdue()
        period = self.session.get(Period, period_id)
        if period is None:
            raise Missing("Không tìm thấy đợt khóa luận.")
        return period

    def read_list(self, ended: bool | None = None) -> Sequence[Period]:
        self.end_overdue()
        query = select(Period).order_by(Period.year.desc())
        if ended is not None:
            query = query.where(
                Period.ended_on.is_not(None) if ended else Period.ended_on.is_(None)
            )
        return self.session.scalars(query).all()

    def read_students(self, period: Period) -> Sequence[Student]:
        query = (
            select(Student)
            .join(Enrollment, Enrollment.student_id == Student.id)
            .where(Enrollment.period_id == period.id)
            .order_by(Student.code)
        )
        return self.session.scalars(query).all()

    def add(self, period: Period) -> bool:
        try:
            with self.session.begin_nested():
                self.session.add(period)
        except IntegrityError:
            return False
        return True

    def update(self, period: Period) -> None:
        self.session.flush()

    def end_overdue(self) -> None:
        query = (
            select(Period)
            .join(Period.deadlines)
            .join(Deadline.round)
            .where(
                Period.ended_on.is_(None),
                Deadline.name == DeadlineName.FINAL,
                Round.number == 2,
                Deadline.due_at < now(),
            )
        )
        for period in self.session.scalars(query):
            period.update_end()

    def has_ended_on(self, day: date) -> bool:
        self.end_overdue()
        query = select(Period.id).where(Period.ended_on == day)
        return self.session.scalar(select(query.exists())) or False

    def has_year(self, year: str) -> bool:
        query = select(Period.id).where(Period.year == year)
        return self.session.scalar(select(query.exists())) or False

    def is_passed(self, year: str) -> bool:
        query = select(Enrollment.id).join(Enrollment.period).where(Period.year > year)
        return self.session.scalar(select(query.exists())) or False

    def find_current(self) -> Period | None:
        self.end_overdue()
        query = select(Period).where(Period.ended_on.is_(None)).order_by(Period.year).limit(1)
        return self.session.scalars(query).one_or_none()

    def current(self) -> Period:
        period = self.find_current()
        if period is None:
            raise Refused("Chưa có đợt khóa luận đang mở.")
        return period


class RoundDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read(self, round_id: int) -> Round:
        PeriodDB(self.session).end_overdue()
        round_ = self.session.get(Round, round_id)
        if round_ is None:
            raise Missing("Không tìm thấy đợt báo cáo.")
        return round_

    def read_remuneration(self, round_: Round) -> list[Remuneration]:
        return Remuneration.tally(round_, self.read_working(round_), self.read_graders(round_))

    def read_working(self, round_: Round) -> Sequence[Enrollment]:
        deadline = DeadlineDB(self.session).read_one(round_.period, DeadlineName.THESIS, round_)
        query = (
            select(Enrollment)
            .where(Enrollment.round_id == round_.id, Enrollment.supervisors.any())
            .options(selectinload(Enrollment.supervisors).selectinload(Supervisor.lecturer))
        )
        if deadline.is_locked():
            submitted = select(Thesis.enrollment_id).where(Thesis.round_id == round_.id)
            query = query.where(Enrollment.id.in_(submitted))
        return self.session.scalars(query).all()

    def read_graders(self, round_: Round) -> Sequence[CouncilMember]:
        query = (
            select(CouncilMember)
            .join(GradingCouncil, GradingCouncil.id == CouncilMember.council_id)
            .join(Thesis, Thesis.id == GradingCouncil.thesis_id)
            .where(Thesis.round_id == round_.id)
            .options(selectinload(CouncilMember.lecturer))
        )
        return self.session.scalars(query).all()


class EnrollmentDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_of(self, period: Period, student: User) -> Enrollment | None:
        query = select(Enrollment).where(
            Enrollment.period_id == period.id, Enrollment.student_id == student.id
        )
        return self.session.scalars(query).one_or_none()

    def read_of(self, period: Period, student: User) -> Enrollment:
        enrollment = self.find_of(period, student)
        if enrollment is None:
            raise Refused("Bạn chưa có trong đợt khóa luận này.")
        return enrollment

    def read(self, period: Period, student: User) -> Enrollment:
        enrollment = self.find_of(period, student)
        if enrollment is None:
            raise Missing("SV không có trong đợt khóa luận này.")
        return enrollment

    def read_list(self, period: Period) -> Sequence[Enrollment]:
        query = (
            select(Enrollment)
            .join(Enrollment.student)
            .where(Enrollment.period_id == period.id)
            .options(
                selectinload(Enrollment.student).selectinload(Student.major),
                selectinload(Enrollment.registration).selectinload(Registration.signatures),
            )
            .order_by(Student.code)
        )
        return self.session.scalars(query).all()

    def lock(self, enrollment: Enrollment) -> None:
        query = select(Enrollment.id).where(Enrollment.id == enrollment.id).with_for_update()
        self.session.execute(query)
        self.session.refresh(enrollment)

    def add(self, enrollment: Enrollment) -> bool:
        try:
            with self.session.begin_nested():
                self.session.add(enrollment)
        except IntegrityError:
            return False
        return True

    def remove(self, enrollment: Enrollment) -> bool:
        try:
            with self.session.begin_nested():
                if enrollment.registration:
                    self.session.delete(enrollment.registration)
                self.session.delete(enrollment)
        except IntegrityError:
            return False
        return True


class DeadlineDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read(self, period: Period, deadline_id: int) -> Deadline:
        query = select(Deadline).where(Deadline.id == deadline_id, Deadline.period_id == period.id)
        deadline = self.session.scalars(query).one_or_none()
        if deadline is None:
            raise Missing("Không tìm thấy lần nộp.")
        return deadline

    def read_list(self, period: Period) -> Sequence[Deadline]:
        query = select(Deadline).where(Deadline.period_id == period.id).order_by(Deadline.id)
        return self.session.scalars(query).all()

    def read_one(self, period: Period, name: DeadlineName, round_: Round | None = None) -> Deadline:
        query = select(Deadline).where(
            Deadline.period_id == period.id,
            Deadline.name == name,
            Deadline.round_id == (round_.id if round_ else None),
        )
        return self.session.scalars(query).one()
