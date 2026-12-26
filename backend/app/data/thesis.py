from collections.abc import Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.business.council import CouncilMember, GradingCouncil
from app.business.errors import Missing
from app.business.period import Enrollment, Round
from app.business.registration import Registration
from app.business.status import NOT_SCANNED
from app.business.thesis import ScanResult, Thesis
from app.business.user import User
from app.data.log import ActivityLogDB, EmailDB
from app.data.period import EnrollmentDB


class ThesisDB:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.emails = EmailDB(session)
        self.logs = ActivityLogDB(session)

    def read(self, thesis_id: int) -> Thesis:
        thesis = self.session.get(Thesis, thesis_id)
        if thesis is None:
            raise Missing("Không tìm thấy khóa luận.")
        return thesis

    def read_of(self, enrollment: Enrollment, round_: Round) -> Thesis | None:
        query = select(Thesis).where(
            Thesis.enrollment_id == enrollment.id, Thesis.round_id == round_.id
        )
        return self.session.scalars(query).one_or_none()

    def read_earlier(self, enrollment: Enrollment) -> Sequence[Thesis]:
        query = (
            select(Thesis)
            .where(Thesis.enrollment_id == enrollment.id, Thesis.round_id != enrollment.round_id)
            .order_by(Thesis.round_id)
        )
        return self.session.scalars(query).all()

    def read_list(self, round_: Round, result: str | None = None) -> Sequence[Thesis]:
        enrollment = selectinload(Thesis.enrollment)
        query = (
            select(Thesis)
            .join(Thesis.enrollment)
            .outerjoin(Thesis.scan)
            .where(
                Thesis.round_id == round_.id,
                or_(ScanResult.id.is_not(None), Enrollment.round_id == round_.id),
            )
            .options(
                enrollment.selectinload(Enrollment.student),
                enrollment.selectinload(Enrollment.registration).selectinload(Registration.topic),
                selectinload(Thesis.scan),
            )
            .order_by(Thesis.submitted_at, Thesis.id)
        )
        if result == NOT_SCANNED:
            query = query.where(ScanResult.id.is_(None))
        elif result is not None:
            query = query.where(ScanResult.result == result)
        return self.session.scalars(query).all()

    def add(self, thesis: Thesis) -> None:
        self.session.add(thesis)
        self.session.flush()

    def update(self, thesis: Thesis) -> None:
        self.session.flush()

    def save_scan(self, scan: ScanResult) -> None:
        self.session.add(scan)
        self.session.flush()

    def lock(self, enrollment: Enrollment) -> None:
        EnrollmentDB(self.session).lock(enrollment)

    def refresh(self, thesis: Thesis) -> None:
        self.session.refresh(thesis)

    def has_council(self, thesis: Thesis) -> bool:
        query = select(GradingCouncil.id).where(GradingCouncil.thesis_id == thesis.id)
        return self.session.scalar(select(query.exists())) or False

    def council_ids(self, round_: Round) -> set[int]:
        query = (
            select(GradingCouncil.thesis_id)
            .join(GradingCouncil.thesis)
            .where(Thesis.round_id == round_.id)
        )
        return set(self.session.scalars(query))

    def has_member(self, thesis: Thesis, user: User) -> bool:
        query = (
            select(CouncilMember.id)
            .join(GradingCouncil, GradingCouncil.id == CouncilMember.council_id)
            .where(GradingCouncil.thesis_id == thesis.id, CouncilMember.lecturer_id == user.id)
        )
        return self.session.scalar(select(query.exists())) or False
