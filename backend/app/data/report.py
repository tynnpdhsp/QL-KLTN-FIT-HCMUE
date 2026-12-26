from collections.abc import Iterable, Mapping, Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.business.errors import Missing
from app.business.outline import Outline, PlannedTask
from app.business.period import Enrollment, Period
from app.business.registration import Registration
from app.business.report import ProgressReport, scopes_of
from app.business.status import FormStatus
from app.business.user import User
from app.data.log import EmailDB


def ids_of(enrollments: Iterable[Enrollment]) -> list[int]:
    return [item.id for item in enrollments]


class ReportDB:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.emails = EmailDB(session)

    def read(self, report_id: int) -> ProgressReport:
        report = self.session.get(ProgressReport, report_id)
        if report is None:
            raise Missing("Không tìm thấy báo cáo tiến độ.")
        return report

    def read_list(self, enrollment: Enrollment) -> Sequence[ProgressReport]:
        query = (
            select(ProgressReport)
            .where(ProgressReport.enrollment_id == enrollment.id)
            .options(selectinload(ProgressReport.tasks), selectinload(ProgressReport.files))
            .order_by(ProgressReport.id.desc())
        )
        return self.session.scalars(query).all()

    def read_latest(self, enrollments: Iterable[Enrollment]) -> Mapping[int, ProgressReport]:
        latest = (
            select(func.max(ProgressReport.id))
            .where(ProgressReport.enrollment_id.in_(ids_of(enrollments)))
            .group_by(ProgressReport.enrollment_id)
        )
        query = select(ProgressReport).where(ProgressReport.id.in_(latest))
        reports = self.session.scalars(query.options(selectinload(ProgressReport.tasks)))
        return {report.enrollment_id: report for report in reports}

    def count_tasks(self, enrollments: Iterable[Enrollment]) -> Mapping[int, int]:
        query = (
            select(Outline.enrollment_id, func.count(PlannedTask.id))
            .join(PlannedTask, PlannedTask.outline_id == Outline.id)
            .where(
                Outline.status == FormStatus.DONE,
                Outline.enrollment_id.in_(ids_of(enrollments)),
            )
            .group_by(Outline.enrollment_id)
        )
        return dict(self.session.execute(query).all())

    def read_enrollment(self, enrollment_id: int) -> Enrollment:
        enrollment = self.session.get(Enrollment, enrollment_id)
        if enrollment is None:
            raise Missing("Không tìm thấy SV.")
        return enrollment

    def read_followed(self, period: Period, viewer: User) -> list[Enrollment]:
        query = (
            select(Enrollment)
            .join(Enrollment.registration)
            .where(Enrollment.period_id == period.id, Registration.status == FormStatus.DONE)
            .options(
                selectinload(Enrollment.student),
                selectinload(Enrollment.registration).selectinload(Registration.topic),
                selectinload(Enrollment.supervisors),
            )
            .order_by(Enrollment.id)
        )
        return [item for item in self.session.scalars(query) if scopes_of(item, viewer)]

    def add(self, report: ProgressReport) -> None:
        self.session.add(report)
        self.session.flush()

    def update(self, report: ProgressReport) -> None:
        self.session.flush()

    def lock(self, report: ProgressReport) -> None:
        query = select(ProgressReport.id).where(ProgressReport.id == report.id)
        self.session.execute(query.with_for_update())
        self.session.refresh(report)
