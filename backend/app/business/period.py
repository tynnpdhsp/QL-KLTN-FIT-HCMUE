from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.clock import now, today
from app.business.errors import Invalid, Refused
from app.business.log import ActivityLog, Email
from app.business.status import DeadlineName
from app.business.user import Student, User
from app.config import settings

if TYPE_CHECKING:
    from app.business.registration import Registration
    from app.business.remuneration import Remuneration
    from app.business.supervisor import Supervisor
    from app.data.form import FormDB
    from app.data.log import ActivityLogDB, EmailDB
    from app.data.period import DeadlineDB, EnrollmentDB, PeriodDB, RoundDB
    from app.data.remuneration import RegulationDB, RemunerationDB

SCHEDULE = (
    (DeadlineName.REGISTRATION, None, True),
    (DeadlineName.OUTLINE, None, True),
    (DeadlineName.REVISED_OUTLINE, None, False),
    (DeadlineName.THESIS, 1, True),
    (DeadlineName.EXTENSION, 1, False),
    (DeadlineName.FINAL, 1, True),
    (DeadlineName.THESIS, 2, True),
    (DeadlineName.FINAL, 2, True),
)
ENDED = "Đợt khóa luận đã kết thúc nên không sửa được."
REGISTERED = "SV đã gửi phiếu đăng ký nên không gỡ được."


def is_within(value: int | None, low: int, high: int) -> bool:
    return value is not None and low <= value <= high


def show(at: datetime) -> str:
    return f"{at:%H:%M %d/%m/%Y}"


class Period(Base):
    __tablename__ = "Đợt khóa luận"

    id: Mapped[int] = mapped_column("mã đợt khóa luận", primary_key=True)
    year: Mapped[str] = mapped_column("năm học", String(20))
    extension_months: Mapped[int | None] = mapped_column("số tháng gia hạn")
    extension_until: Mapped[date | None] = mapped_column("ngày kết thúc gia hạn")
    remind_days: Mapped[int | None] = mapped_column("số ngày nhắc trước hạn")
    max_file_mb: Mapped[int | None] = mapped_column("dung lượng tệp tối đa")
    ended_on: Mapped[date | None] = mapped_column("ngày kết thúc")
    rounds: Mapped[list[Round]] = relationship(back_populates="period", order_by="Round.number")
    deadlines: Mapped[list[Deadline]] = relationship(
        back_populates="period", order_by="Deadline.id"
    )

    @staticmethod
    def create(start_year: int | None) -> Period:
        if not is_within(start_year, 2000, 2100):
            raise Invalid("Năm bắt đầu không hợp lệ.")
        rounds = {number: Round(number=number) for number in (1, 2)}
        return Period(
            year=f"{start_year} – {start_year + 1}",
            remind_days=3,
            max_file_mb=20,
            rounds=list(rounds.values()),
            deadlines=[
                Deadline(name=name, round=rounds.get(number), required=required)
                for name, number, required in SCHEDULE
            ],
        )

    @staticmethod
    def search(periods: PeriodDB, ended: bool | None = None) -> Sequence[Period]:
        return periods.read_list(ended)

    @staticmethod
    def add(periods: PeriodDB, period: Period) -> None:
        taken = Refused("Năm học này đã có đợt khóa luận.")
        if periods.has_year(period.year):
            raise taken
        if periods.is_passed(period.year):
            raise Refused("Năm học này đã qua nên không tạo được đợt.")
        if not periods.add(period):
            raise taken

    def set_parameters(
        self, periods: PeriodDB, remind_days: int | None, max_file_mb: int | None
    ) -> None:
        self.check_open()
        if not is_within(remind_days, 1, 30):
            raise Invalid("Số ngày nhắc phải từ 1 đến 30.")
        if not is_within(max_file_mb, 1, 100):
            raise Invalid("Dung lượng tệp phải từ 1 đến 100 MB.")
        self.remind_days, self.max_file_mb = remind_days, max_file_mb
        periods.update(self)

    def set_extension(self, periods: PeriodDB, months: int | None, until: date | None) -> None:
        self.check_open()
        if not is_within(months, 1, 12):
            raise Invalid("Số tháng gia hạn phải từ 1 đến 12.")
        if until is None:
            raise Invalid("Hãy nhập ngày kết thúc gia hạn.")
        self.extension_months, self.extension_until = months, until
        periods.update(self)

    def add_student(self, enrollments: EnrollmentDB, student: Student) -> Enrollment:
        self.check_open()
        enrollment = Enrollment(student=student, period=self)
        if enrollments.find_of(self, student) or not enrollments.add(enrollment):
            raise Refused("SV đã có trong đợt.")
        return enrollment

    def remove_student(
        self, enrollments: EnrollmentDB, forms: FormDB, enrollment: Enrollment
    ) -> None:
        self.check_open()
        if enrollment.registration:
            forms.lock(enrollment.registration)
        if enrollment.has_registered() or not enrollments.remove(enrollment):
            raise Refused(REGISTERED)

    def is_ended(self) -> bool:
        return self.ended_on is not None or self.last_deadline().is_overdue()

    def check_open(self) -> None:
        if self.is_ended():
            raise Refused(ENDED)

    def last_deadline(self) -> Deadline:
        return next(
            item
            for item in self.deadlines
            if item.name == DeadlineName.FINAL and item.round and item.round.number == 2
        )

    def update_end(self) -> None:
        last = self.last_deadline()
        self.ended_on = last.due_at.date() if last.is_overdue() else None


class Round(Base):
    __tablename__ = "Đợt báo cáo"

    id: Mapped[int] = mapped_column("mã đợt báo cáo", primary_key=True)
    number: Mapped[int] = mapped_column("số thứ tự")
    period_id: Mapped[int] = mapped_column("mã đợt khóa luận", ForeignKey(Period.id))
    period: Mapped[Period] = relationship(back_populates="rounds")

    def paid_limit(self, regulations: RegulationDB) -> int:
        from app.business.remuneration import Regulation

        day = self.period.ended_on or today()
        return Regulation.search(regulations, day).max_paid_topics

    def remuneration(
        self, rounds: RoundDB, regulations: RegulationDB, adjusted: RemunerationDB
    ) -> list[Remuneration]:
        from app.business.remuneration import Remuneration

        used = Counter()
        for earlier in self.period.rounds:
            if earlier.number < self.number:
                for row in earlier.remuneration(rounds, regulations, adjusted):
                    used[row.lecturer] += row.paid
        limit = self.paid_limit(regulations)
        rows = {row.lecturer: row for row in rounds.read_remuneration(self)}
        for lecturer, row in rows.items():
            row.paid = min(row.supervised, max(0, limit - used[lecturer]))
        rows |= {row.lecturer: row for row in Remuneration.search(adjusted, self)}
        return sorted((row for row in rows.values() if any(row.numbers())), key=Remuneration.place)


class Deadline(Base):
    __tablename__ = "Lần nộp"

    id: Mapped[int] = mapped_column("mã lần nộp", primary_key=True)
    name: Mapped[str] = mapped_column("tên lần nộp", String(100))
    due_at: Mapped[datetime | None] = mapped_column("hạn nộp")
    required: Mapped[bool] = mapped_column("tính bắt buộc")
    period_id: Mapped[int] = mapped_column("mã đợt khóa luận", ForeignKey(Period.id))
    round_id: Mapped[int | None] = mapped_column("mã đợt báo cáo", ForeignKey(Round.id))
    period: Mapped[Period] = relationship(back_populates="deadlines")
    round: Mapped[Round | None] = relationship()

    @staticmethod
    def search(deadlines: DeadlineDB, period: Period) -> Sequence[Deadline]:
        return deadlines.read_list(period)

    @property
    def label(self) -> str:
        return f"{self.name}, đợt báo cáo {self.round.number}" if self.round else self.name

    def is_overdue(self) -> bool:
        return self.due_at is not None and now() > self.due_at

    def is_locked(self) -> bool:
        return self.is_overdue() or self.period.is_ended()

    def set_due(
        self,
        periods: PeriodDB,
        emails: EmailDB,
        logs: ActivityLogDB,
        user: User,
        due_at: datetime | None,
    ) -> None:
        period, old = self.period, self.due_at
        is_last = self is period.last_deadline()
        if period.ended_on and (not is_last or periods.is_passed(period.year)):
            raise Refused(ENDED)
        if due_at is None:
            raise Invalid("Hãy nhập hạn nộp.")
        if due_at == old:
            return
        self.due_at = due_at
        if is_last:
            period.update_end()
        periods.update(period)
        news = f"Khoa đặt hạn cho lần nộp “{self.label}” là {show(due_at)}."
        if old:
            change = f"từ {show(old)} thành {show(due_at)}"
            news = f"Khoa đổi hạn của lần nộp “{self.label}” {change}."
            content = f"{self.label}, năm học {period.year}: {change}"
            ActivityLog.write(logs, user, "Đổi hạn nộp", content)
        for student in periods.read_students(period):
            body = f"Chào {student.name},\n\n{news}\n\nXem các hạn nộp: {settings.site_url}"
            Email.send(emails, student, f"Hạn nộp: {self.name}", body)


class Enrollment(Base):
    __tablename__ = "SV của đợt"

    id: Mapped[int] = mapped_column("mã SV của đợt", primary_key=True)
    student_id: Mapped[int] = mapped_column("mã SV", ForeignKey(Student.id))
    period_id: Mapped[int] = mapped_column("mã đợt khóa luận", ForeignKey(Period.id))
    round_id: Mapped[int | None] = mapped_column("mã đợt báo cáo", ForeignKey(Round.id))
    student: Mapped[Student] = relationship()
    period: Mapped[Period] = relationship()
    round: Mapped[Round | None] = relationship()
    registration: Mapped[Registration | None] = relationship(
        "Registration", uselist=False, viewonly=True
    )
    supervisors: Mapped[list[Supervisor]] = relationship(
        "Supervisor", viewonly=True, order_by="Supervisor.role"
    )

    @staticmethod
    def search(enrollments: EnrollmentDB, period: Period) -> Sequence[Enrollment]:
        return enrollments.read_list(period)

    def has_registered(self) -> bool:
        return self.registration is not None and self.registration.submitted_at is not None

    def paid_supervisor(self) -> Supervisor:
        return next((item for item in self.supervisors if item.paid), self.supervisors[0])
