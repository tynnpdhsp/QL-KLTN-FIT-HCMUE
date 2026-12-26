from __future__ import annotations

from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.business.ballot import Ballot, BallotMinutes
from app.business.change import TopicChange
from app.business.clock import now
from app.business.council import Council, CouncilMember, GradingCouncil, OutlineCouncil
from app.business.extension import ExtensionRequest
from app.business.form import Approval, ApprovalForm, Form, Signature
from app.business.outline import Outline, OutlineMinutes, PlannedTask
from app.business.period import Deadline, Enrollment, Period, Round
from app.business.registration import Registration
from app.business.remuneration import Regulation, RegulationQuota
from app.business.report import ProgressReport, ReportFile, percent_of, plan_of
from app.business.review import OutlineReview
from app.business.status import (
    ApprovalResult,
    BallotDuty,
    Conclusion,
    DeadlineName,
    Duty,
    FormStatus,
    Level,
    RoleName,
    ScanStatus,
    SupervisorRole,
    TopicStatus,
    UserStatus,
    waiting,
)
from app.business.supervisor import Supervisor
from app.business.thesis import ScanResult, Thesis
from app.business.topic import Topic
from app.business.user import NO_PASSWORD, Lecturer, Student, User
from app.data.user import DepartmentDB, MajorDB, UserDB
from app.infrastructure import storage
from app.infrastructure.security import hash_password
from app.setup import add_catalogs
from sample import people, progress, topics

FILES = Path(__file__).parent / "files"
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
DAYS_AHEAD = (7, 14, 21, 30, 30, 45, 90, 105)
OLD_DATES = (
    date(2025, 10, 15),
    date(2025, 11, 15),
    date(2025, 12, 1),
    date(2026, 4, 15),
    date(2026, 4, 15),
    date(2026, 5, 31),
    date(2026, 7, 15),
    date(2026, 8, 31),
)
DAYS_AGO = {
    **{3: 2, 4: 3, 5: 4, 6: 5, 7: 4, 8: 9, 9: 8, 10: 20, 11: 19},
    **{21: 4, 22: 2, 23: 8, 24: 12},
}
EXTENSION_MONTHS = 3
ENROLLED = (*range(1, 19), *range(21, 31))
ROUNDS = {**dict.fromkeys((*range(12, 18), 25, 28, 29, 30), 1), 18: 2}
INVITED = {17: "gv05", 21: "gv07"}
STOPS = {
    4: Level.MAIN_SUPERVISOR,
    5: Level.DEPARTMENT,
    6: Level.DEAN,
    21: Level.SECOND_SUPERVISOR,
    22: Level.MAIN_SUPERVISOR,
}
TASKS = (
    ("1 – 2", "Khảo sát hiện trạng, thu thập tài liệu", None),
    ("3 – 5", "Phân tích yêu cầu và thiết kế", None),
    ("6 – 11", "Cài đặt các chức năng chính", "Báo cáo GVHD mỗi tuần"),
    ("12 – 13", "Thử nghiệm và đánh giá", None),
    ("14 – 15", "Hoàn thiện khóa luận", None),
)
REMARKS = [
    "Phù hợp với ngành đào tạo, không trùng với đề tài của các đợt trước.",
    "Có ý nghĩa thực tiễn với khoa.",
    "Mục tiêu và đối tượng rõ ràng. Cần nêu cụ thể hơn phạm vi dữ liệu thử nghiệm.",
    "Phù hợp.",
    "Đã nêu các nghiên cứu gần đây, cần bổ sung hai công trình trong nước.",
    "Đầy đủ, đúng trình tự.",
    "Đủ và đáng tin cậy.",
    "Hợp lý với 15 tuần thực hiện.",
]
OUTCOMES = {
    Conclusion.PASSED: "Nội dung phù hợp với mục tiêu và thời gian thực hiện.",
    Conclusion.PASSED_WITH_CHANGES: "Cần bổ sung phần khảo sát người dùng và tiêu chí đánh giá.",
    Conclusion.FAILED: "Phạm vi còn quá rộng, chưa nêu được phương pháp đánh giá kết quả.",
}
COMMENTS = {
    Level.MAIN_SUPERVISOR: "Đồng ý hướng dẫn.",
    Level.SECOND_SUPERVISOR: "Đồng ý cùng hướng dẫn.",
    Level.DEPARTMENT: "Bộ môn đồng ý.",
    Level.DEAN: "Khoa đồng ý.",
    Level.COUNCIL_CHAIR: "Đồng ý với nội dung biên bản.",
    Level.BALLOT_HEAD: "Đồng ý với kết quả kiểm phiếu.",
}
GUIDING = (Level.MAIN_SUPERVISOR, Level.SECOND_SUPERVISOR)


class Loader:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.users: dict[str, User] = {}
        self.files: dict[str, str] = {}
        self.today = now()
        self.clock = self.today
        self.password = hash_password(people.PASSWORD)

    def add[T](self, item: T) -> T:
        self.session.add(item)
        self.session.flush()
        return item

    def tick(self) -> datetime:
        self.clock += timedelta(hours=2)
        if not 8 <= self.clock.hour < 17:
            day = self.clock.date() + timedelta(days=self.clock.hour >= 17)
            self.clock = datetime.combine(day, time(8, self.clock.minute))
        return self.clock

    def meet(self, day: date) -> datetime:
        at = datetime.combine(day, time(8))
        self.clock = at + timedelta(minutes=self.clock.minute)
        return at

    def days_ago(self, days: int) -> date:
        return self.today.date() - timedelta(days=days)

    def file(self, name: str) -> str:
        if name not in self.files:
            path = FILES / name
            self.files[name] = storage.save_bytes(path.read_bytes(), path.suffix[1:])
        return self.files[name]

    def run(self) -> None:
        self.load_people()
        self.load_old_period()
        self.load_current_period()

    def load_people(self) -> None:
        add_catalogs(self.session)
        roles = {role.name: role for role in UserDB(self.session).read_roles(RoleName)}
        departments = DepartmentDB(self.session).read_list()
        majors = MajorDB(self.session).read_list()
        regulation = Regulation(
            max_paid_topics=5, pass_score=Decimal("4.0"), effective_on=date(2025, 9, 1)
        )
        regulation.quotas = [
            RegulationQuota(degree=degree, max_students=limit)
            for degree, limit in people.QUOTAS.items()
        ]
        self.add(regulation)
        for index, (account, (name, role)) in enumerate(people.STAFF.items()):
            self.users[account] = self.add(
                User(**self.account(account, name, index), roles=[roles[role]])
            )
        for index, (account, info) in enumerate(people.LECTURERS.items(), 10):
            name, title, degree, department = info
            names = [RoleName.LECTURER]
            if account.startswith("bm"):
                names.append(RoleName.DEPARTMENT)
            self.users[account] = self.add(
                Lecturer(
                    **self.account(account, name, index),
                    roles=[roles[item] for item in names],
                    title=title,
                    degree=degree,
                    workplace=people.OUTSIDE if department is None else people.WORKPLACE,
                    department=None if department is None else departments[department],
                )
            )
        for prefix, names, course in (
            ("sv", people.STUDENTS, 49),
            ("cu", people.OLD_STUDENTS, 48),
        ):
            for index, name in enumerate(names, 1):
                account = f"{prefix}{index:02}"
                self.users[account] = self.add(
                    Student(
                        **self.account(account, name, 30 + index),
                        roles=[roles[RoleName.STUDENT]],
                        code=f"{course}.01.104.9{index:02}",
                        birthday=date(1956 + course, 1 + index % 12, 1 + index),
                        birthplace="Thành phố Hồ Chí Minh",
                        course=str(course),
                        class_name=f"{course}.01.CNTT{'ABC'[index % 3]}",
                        program="Chính quy",
                        major=majors[1 if index % 4 else 0],
                    )
                )

    def account(self, account: str, name: str, index: int) -> dict[str, str]:
        return {
            "name": name,
            "email": f"{account}{people.DOMAIN}",
            "phone": f"09000000{index:02}",
            "address": "280 An Dương Vương, Thành phố Hồ Chí Minh",
            "password_hash": NO_PASSWORD if account == people.NEW_STUDENT else self.password,
            "status": UserStatus.ACTIVE,
        }

    def lecturer(self, account: str) -> Lecturer:
        user = self.users[account]
        assert isinstance(user, Lecturer)
        return user

    def period(self, year: str, dates: list[date], ended_on: date | None) -> Period:
        period = Period(
            year=year,
            remind_days=3,
            max_file_mb=20,
            extension_months=EXTENSION_MONTHS,
            extension_until=dates[6],
            ended_on=ended_on,
        )
        period.rounds = [Round(number=1), Round(number=2)]
        self.add(period)
        for (name, number, required), day in zip(SCHEDULE, dates, strict=True):
            self.add(
                Deadline(
                    name=name,
                    due_at=datetime(day.year, day.month, day.day, 23, 59),
                    required=required,
                    period=period,
                    round=period.rounds[number - 1] if number else None,
                )
            )
        return period

    def enroll(self, account: str, period: Period, round_number: int | None = None) -> Enrollment:
        return self.add(
            Enrollment(
                student=self.users[account],
                period=period,
                round=period.rounds[round_number - 1] if round_number else None,
            )
        )

    def topic(
        self,
        period: Period,
        lecturer: str,
        title: str,
        description: str,
        status: TopicStatus = TopicStatus.APPROVED,
        **more: object,
    ) -> Topic:
        owner = self.lecturer(lecturer)
        return self.add(
            Topic(
                title=title,
                description=description,
                status=status,
                period=period,
                lecturer=owner,
                department=owner.department,
                **more,
            )
        )

    def sign(self, form: Form, person: User) -> datetime:
        at = self.tick()
        image = self.file(f"chu_ky_{person.id % 4 + 1}.png")
        self.add(Signature(image=image, signed_at=at, form=form, person=person))
        return at

    def agree(self, form: ApprovalForm, until: Level | None = None) -> None:
        users = UserDB(self.session)
        for number, level in enumerate(form.levels(), 1):
            if level == until:
                form.status = waiting(level)
                break
            person = form.approvers(level, users)[0]
            at, guides = self.sign(form, person), isinstance(form, Registration)
            self.add(
                Approval(
                    level=number,
                    result=ApprovalResult.AGREED,
                    comment=COMMENTS[level] if guides or level not in GUIDING else "Đồng ý.",
                    at=at,
                    form=form,
                    person=person,
                )
            )
            if guides and level in GUIDING:
                role = SupervisorRole(level)
                self.add(Supervisor(role=role, enrollment=form.enrollment, lecturer=person))
        else:
            form.status = FormStatus.DONE
            self.session.expire(form, ["signatures", "approvals"])
            form.keep_print()
        self.session.flush()
        self.session.expire(form.enrollment, ["supervisors", "registration"])

    def register(
        self, enrollment: Enrollment, topic: Topic, invited: str | None = None, draft: bool = False
    ) -> Registration:
        form = self.add(
            Registration(
                created_on=self.tick().date(),
                status=FormStatus.DRAFT,
                author=enrollment.student,
                transcript=None if draft else self.file("bang_diem.pdf"),
                enrollment=enrollment,
                topic=topic,
                invited_lecturer=self.lecturer(invited) if invited else None,
            )
        )
        if not draft:
            self.sign(form, enrollment.student)
        return form

    def outline(self, enrollment: Enrollment, council: OutlineCouncil | None = None) -> Outline:
        form = self.add(
            Outline(
                created_on=self.tick().date(),
                status=FormStatus.DRAFT,
                author=enrollment.student,
                docx=self.file("de_cuong.docx"),
                pdf=self.file("de_cuong.pdf"),
                weeks=15,
                enrollment=enrollment,
                council=council,
                tasks=[PlannedTask(week=a, task=b, note=c) for a, b, c in TASKS],
            )
        )
        self.sign(form, enrollment.student)
        return form

    def change(self, enrollment: Enrollment, title: str) -> TopicChange:
        form = TopicChange.blank(enrollment)
        form.created_on = self.tick().date()
        form.write(title, topics.describe(title))
        self.add(form)
        self.sign(form, enrollment.student)
        return form

    def extension(self, enrollment: Enrollment, reason: str) -> ExtensionRequest:
        form = ExtensionRequest.blank(enrollment)
        form.created_on = self.tick().date()
        form.write(reason)
        self.add(form)
        self.sign(form, enrollment.student)
        return form

    def report(
        self, enrollment: Enrollment, outline: Outline | None, sent: progress.Report
    ) -> None:
        plan = plan_of(outline)
        self.add(
            ProgressReport(
                sent_on=self.days_ago(sent.days_ago),
                work_done=sent.work,
                problems=sent.problems or None,
                percent=percent_of(sent.done, len(plan)),
                comment={str(self.users[name].id): text for name, text in sent.comments.items()}
                or None,
                enrollment=enrollment,
                tasks=plan[: sent.done],
                files=[ReportFile(name=name, file=self.file(copy)) for name, copy in sent.files],
            )
        )

    def council[C: Council](self, council: C, *members: tuple[str, Duty, BallotDuty | None]) -> C:
        self.add(council)
        for account, duty, ballot_duty in members:
            self.add(
                CouncilMember(
                    duty=duty,
                    ballot_duty=ballot_duty,
                    council=council,
                    lecturer=self.lecturer(account),
                )
            )
        return council

    def outline_council(self, period: Period, at: datetime, *accounts: str) -> OutlineCouncil:
        duties = (Duty.CHAIR, Duty.SECRETARY, Duty.MEMBER)
        members = [(name, duty, None) for name, duty in zip(accounts, duties, strict=True)]
        council = OutlineCouncil(meets_at=at, place="Phòng A101", period=period)
        return self.council(council, *members)

    def review(
        self, outline: Outline, reviewer: Lecturer, conclusion: Conclusion = Conclusion.PASSED
    ) -> OutlineReview:
        form = self.add(
            OutlineReview(
                created_on=self.tick().date(),
                status=FormStatus.DRAFT,
                author=reviewer,
                remarks=REMARKS,
                other="",
                title_opinion="Giữ nguyên tên đề tài.",
                conclusion=conclusion,
                outline=outline,
            )
        )
        self.sign(form, reviewer)
        form.status = FormStatus.DONE
        self.session.expire(form, ["signatures"])
        form.keep_print()
        self.session.flush()
        return form

    def minutes(
        self, outline: Outline, conclusion: Conclusion = Conclusion.PASSED
    ) -> OutlineMinutes:
        secretary = next(m for m in outline.council.members if m.duty == Duty.SECRETARY)
        form = self.add(
            OutlineMinutes(
                created_on=self.tick().date(),
                status=FormStatus.DRAFT,
                author=secretary.lecturer,
                progress="Sinh viên trình bày đề cương trong 10 phút. Hội đồng đặt ba câu hỏi, "
                "sinh viên trả lời đủ. Hội đồng thảo luận và thống nhất kết luận.",
                title_opinion="Giữ nguyên tên đề tài.",
                content_opinion=OUTCOMES[conclusion],
                conclusion=conclusion,
                allow_resubmit=True if conclusion == Conclusion.FAILED else None,
                outline=outline,
            )
        )
        self.sign(form, secretary.lecturer)
        return form

    def thesis(self, enrollment: Enrollment, percent: int | None = None) -> Thesis:
        thesis = self.add(
            Thesis(
                docx=self.file("khoa_luan.docx"),
                pdf=self.file("khoa_luan.pdf"),
                submitted_at=self.tick(),
                enrollment=enrollment,
                round=enrollment.round,
            )
        )
        if percent is not None:
            result = ScanStatus.PASSED if percent <= 20 else ScanStatus.FAILED
            thesis.scan = ScanResult(
                file=self.file("ket_qua_quet.pdf"), percent=percent, result=result
            )
            self.session.flush()
        return thesis

    def grading_council(
        self, thesis: Thesis, at: datetime, accounts: tuple[str, str, str], head: str
    ) -> GradingCouncil:
        duties = (Duty.CHAIR, Duty.SECRETARY, Duty.REVIEWER)
        members = []
        for name, duty in zip(accounts, duties, strict=True):
            ballot_duty = {head: BallotDuty.HEAD, accounts[1]: BallotDuty.SECRETARY}.get(name)
            members.append((name, duty, ballot_duty))
        council = GradingCouncil(
            meets_at=at, place="Phòng B203", period=thesis.enrollment.period, thesis=thesis
        )
        return self.council(council, *members)

    def ballots(self, council: GradingCouncil, *scores: str) -> BallotMinutes:
        secretary = next(m for m in council.members if m.ballot_duty == BallotDuty.SECRETARY)
        values = [Decimal(score) for score in scores]
        form = self.add(
            BallotMinutes(
                created_on=self.tick().date(),
                status=FormStatus.DRAFT,
                author=secretary.lecturer,
                issued=3,
                unused=0,
                valid_count=3,
                invalid_count=0,
                average=(sum(values) / 3).quantize(Decimal("0.1")),
                council=council,
                ballots=[
                    Ballot(score=value, valid=True, member=member)
                    for value, member in zip(values, council.members, strict=True)
                ],
            )
        )
        self.sign(form, secretary.lecturer)
        return form

    def load_old_period(self) -> None:
        self.clock = datetime(2025, 10, 1, 8, 0)
        period = self.period("2025 – 2026", list(OLD_DATES), date(2026, 8, 31))
        councils = {
            **dict.fromkeys((1, 2, 3, 4), ("bm01", "gv05", "gv06")),
            **dict.fromkeys((5, 6), ("bm02", "gv05", "gv04")),
            7: ("bm02", "gv03", "gv06"),
            9: ("bm01", "gv03", "gv06"),
            10: ("bm02", "gv03", "gv04"),
        }
        for index, (lecturer, title) in topics.OLD.items():
            enrollment = self.enroll(f"cu{index:02}", period, 2 if index > 8 else 1)
            topic = self.topic(period, lecturer, title, topics.describe(title))
            self.agree(self.register(enrollment, topic, "gv05" if index in (7, 10) else None))
            if index == 10:
                next(item for item in enrollment.supervisors if item.role == "GVHD phụ").paid = True
            if index > 8:
                self.agree(self.extension(enrollment, progress.OLD_REASON))
            if index in councils:
                thesis = self.thesis(enrollment, 8 + index)
                at = self.meet(self.clock.date() + timedelta(days=1))
                council = self.grading_council(thesis, at, councils[index], councils[index][2])
                self.agree(self.ballots(council, "8.0", "8.5", "9.0"))

    def load_current_period(self) -> None:
        period = self.period("2026 – 2027", [self.days_ago(-n) for n in DAYS_AHEAD], None)
        free = {
            name: self.topic(period, name, title, text)
            for name, (title, text) in topics.FREE.items()
        }
        for name, (title, text) in topics.WAITING.items():
            self.topic(period, name, title, text, TopicStatus.WAITING)
        title, text, comment = topics.REJECTED
        self.topic(period, "gv01", title, text, TopicStatus.REJECTED, comment=comment)
        self.topic(period, "gv02", *topics.PROPOSED, student=self.users["sv02"])
        first, second, third, fourth = (
            self.outline_council(period, self.meet(self.days_ago(days)), *accounts)
            for days, *accounts in (
                (25, "bm01", "gv05", "gv04"),
                (10, "bm04", "gv04", "bm03"),
                (1, "bm02", "gv03", "gv06"),
                (-3, "bm03", "gv05", "bm04"),
            )
        )
        councils = {
            **dict.fromkeys((10, 11), third),
            **dict.fromkeys((*range(12, 19), 28, 29, 30), first),
            24: fourth,
            **dict.fromkeys((25, 26, 27), second),
        }

        for index in ENROLLED:
            enrollment = self.enroll(f"sv{index:02}", period, ROUNDS.get(index))
            started = timedelta(days=DAYS_AGO.get(index, 45), minutes=7 * index)
            self.clock = self.today - started
            if index == 3:
                self.register(enrollment, free["gv01"], draft=True)
            if index > 3:
                self.load_student(index, enrollment, councils.get(index))

    def load_student(
        self, index: int, enrollment: Enrollment, council: OutlineCouncil | None
    ) -> None:
        lecturer, title = topics.CHOSEN[index]
        topic = self.topic(enrollment.period, lecturer, title, topics.describe(title))
        form = self.register(enrollment, topic, INVITED.get(index))
        if index == 7:
            self.reject(form, "Bảng điểm chưa có học kỳ gần nhất. Em bổ sung rồi gửi lại.")
            return
        self.agree(form, STOPS.get(index))
        outline = None
        if index not in STOPS and index > 8:
            outline = self.outline(enrollment, council)
            self.agree(outline, Level.MAIN_SUPERVISOR if index == 9 else None)
        if council is not None:
            self.hear(index, outline)
        for sent in progress.REPORTS.get(index, ()):
            self.report(enrollment, outline, sent)
        self.load_changes(index, enrollment)
        self.load_defence(index, enrollment)

    def load_changes(self, index: int, enrollment: Enrollment) -> None:
        if index in progress.CHANGES:
            self.meet(self.days_ago(6 if index == 30 else 1))
            form = self.change(enrollment, progress.CHANGES[index])
            self.agree(form, Level.MAIN_SUPERVISOR if index == 28 else None)
            if index == 30:
                topic = form.topic
                topic.title, topic.description = form.new_title, form.new_description
        if index in progress.REASONS:
            self.meet(self.days_ago({18: 16, 29: 2, 30: 3}[index]))
            request = self.extension(enrollment, progress.REASONS[index])
            if index == 30:
                self.reject(request, progress.REFUSAL)
            else:
                self.agree(request, Level.MAIN_SUPERVISOR if index == 29 else None)

    def load_defence(self, index: int, enrollment: Enrollment) -> None:
        if index not in (13, 14, 15, 16, 17, 29):
            return
        self.meet(self.days_ago({29: 10}.get(index, 28 - index)))
        thesis = self.thesis(enrollment, {14: 35, 15: 12, 16: 9, 17: 6, 29: 41}.get(index))
        if index not in (15, 16, 17):
            return
        accounts, head = {
            15: (("bm01", "gv05", "gv06"), "gv06"),
            16: (("bm02", "gv03", "gv06"), "gv06"),
            17: (("bm01", "gv03", "gv04"), "bm01"),
        }[index]
        at = self.meet(self.days_ago(21 - index))
        grading = self.grading_council(thesis, at, accounts, head)
        if index > 15:
            ballots = self.ballots(grading, "8.0", "8.5", "9.0")
            self.agree(ballots, Level.BALLOT_HEAD if index == 16 else None)

    def hear(self, index: int, outline: Outline) -> None:
        conclusion = {
            25: Conclusion.PASSED_WITH_CHANGES,
            26: Conclusion.FAILED,
            27: Conclusion.FAILED,
        }.get(index, Conclusion.PASSED)
        chair, secretary, member = (item.lecturer for item in outline.council.members)
        signed = {10: (chair, member), 24: (secretary,)}.get(index, (chair, secretary, member))
        for reviewer in signed:
            self.review(outline, reviewer, conclusion)
        if index in (10, 24):
            return
        self.meet(outline.council.meets_at.date())
        minutes = self.minutes(outline, conclusion)
        self.agree(minutes, Level.COUNCIL_CHAIR if index == 11 else None)
        if index == 27:
            outline.revised_docx, outline.revised_pdf = outline.docx, outline.pdf
            again = OutlineMinutes.blank(outline, secretary)
            again.created_on = self.days_ago(2)
            self.add(again)

    def reject(self, form: ApprovalForm, comment: str) -> None:
        [person] = form.approvers(form.levels()[0], UserDB(self.session))
        at = self.sign(form, person)
        self.add(
            Approval(
                level=1,
                result=ApprovalResult.REJECTED,
                comment=comment,
                at=at,
                form=form,
                person=person,
            )
        )
        form.status = FormStatus.REJECTED
        self.session.flush()


def load(session: Session) -> None:
    Loader(session).run()
