from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Literal

from app.business.ballot import BallotMinutes
from app.business.council import GradingCouncil
from app.business.extension import ExtensionRequest
from app.business.outline import Outline, OutlineMinutes
from app.business.period import Deadline, Enrollment, show
from app.business.printing import show_score
from app.business.status import NOT_SCANNED, Conclusion, DeadlineName, FormStatus, ScanStatus
from app.business.thesis import Thesis


class StepName(StrEnum):
    REGISTRATION = "Đăng ký đề tài"
    OUTLINE = "Đề cương"
    THESIS = "Khóa luận"
    DEFENCE = "Bảo vệ"


FINISHED = "Đã bảo vệ"
DOING = {
    StepName.REGISTRATION: "Đang đăng ký đề tài",
    StepName.OUTLINE: "Đang làm đề cương",
    StepName.THESIS: "Đang làm khóa luận",
    StepName.DEFENCE: "Chờ bảo vệ",
}
PAGES = {
    StepName.REGISTRATION: "/registration",
    StepName.OUTLINE: "/outline",
    StepName.THESIS: "/thesis",
    StepName.DEFENCE: "/thesis",
}
EXTENSION = "/extension"


@dataclass
class Step:
    name: StepName
    status: str
    state: Literal["done", "current", "next"]

    @property
    def path(self) -> str:
        return PAGES[self.name]


@dataclass
class Task:
    title: str
    note: str = ""
    action: str = ""
    path: str = ""
    due_at: datetime | None = None


@dataclass
class Progress:
    enrollment: Enrollment
    outline: Outline | None = None
    minutes: OutlineMinutes | None = None
    thesis: Thesis | None = None
    council: GradingCouncil | None = None
    ballot: BallotMinutes | None = None
    extension: ExtensionRequest | None = None

    @property
    def current(self) -> StepName | None:
        registration, scan = self.enrollment.registration, self.thesis and self.thesis.scan
        done = {
            StepName.REGISTRATION: registration and registration.status == FormStatus.DONE,
            StepName.OUTLINE: self.enrollment.round_id is not None,
            StepName.THESIS: scan and scan.result == ScanStatus.PASSED,
            StepName.DEFENCE: self.ballot and self.ballot.status == FormStatus.DONE,
        }
        return next((name for name in StepName if not done[name]), None)

    @property
    def doing(self) -> str:
        return DOING[self.current] if self.current else FINISHED

    @property
    def is_outlined(self) -> bool:
        return self.outline is not None and self.outline.status != FormStatus.DRAFT

    @property
    def failed(self) -> bool:
        minutes = self.minutes
        return (
            minutes is not None
            and minutes.status == FormStatus.DONE
            and minutes.conclusion == Conclusion.FAILED
        )

    def statuses(self) -> dict[StepName, str]:
        registration, outline, thesis = self.enrollment.registration, self.outline, self.thesis
        outlined = outline.status if outline else "Chưa nộp"
        if self.failed:
            outlined = "Không thông qua"
        elif outline and outline.status == FormStatus.DONE and not self.enrollment.round_id:
            outlined = "Chờ hội đồng"
        scanned = thesis.scan.result if thesis and thesis.scan else NOT_SCANNED
        defended = "Chờ kết quả" if self.council else "Chưa có"
        if self.ballot and self.ballot.status == FormStatus.DONE:
            defended = f"{show_score(self.ballot.average)} điểm"
        return {
            StepName.REGISTRATION: registration.status if registration else "Chưa đăng ký",
            StepName.OUTLINE: outlined,
            StepName.THESIS: scanned if thesis else "Chưa nộp",
            StepName.DEFENCE: defended,
        }

    def steps(self) -> list[Step]:
        order, statuses = list(StepName), self.statuses()
        reached = order.index(self.current) if self.current else len(order)
        states = ["done"] * reached + ["current"] + ["next"] * len(order)
        return [
            Step(name, statuses[name], state) for name, state in zip(order, states, strict=False)
        ]

    @property
    def status(self) -> str:
        return self.statuses()[self.current or StepName.DEFENCE]

    def task(self, deadlines: Mapping[DeadlineName, Deadline]) -> Task:
        makers = {
            StepName.REGISTRATION: self.registration_task,
            StepName.OUTLINE: self.outline_task,
            StepName.THESIS: self.thesis_task,
            StepName.DEFENCE: self.defence_task,
        }
        if self.current is None:
            return Task("Bạn đã bảo vệ khóa luận", f"Điểm khóa luận: {self.status}.")
        if self.extension and self.extension.waiting_level and self.council is None:
            note = "Đơn được đồng ý thì bạn nộp khóa luận ở đợt báo cáo 2."
            return Task(
                f"Đơn gia hạn đang chờ {self.extension.waiting_level}", note, "Xem đơn", EXTENSION
            )
        return makers[self.current](deadlines)

    def registration_task(self, deadlines: Mapping[DeadlineName, Deadline]) -> Task:
        due_at, form = deadlines[DeadlineName.REGISTRATION].due_at, self.enrollment.registration
        page = PAGES[StepName.REGISTRATION]
        if form is None:
            note = "Chọn một đề tài còn trống trong danh sách rồi gửi phiếu đăng ký."
            return Task("Chọn đề tài khóa luận", note, "Xem danh sách đề tài", "/topics", due_at)
        if form.waiting_level:
            note = "Hệ thống gửi email cho bạn khi có kết quả."
            return Task(f"Phiếu đăng ký đang chờ {form.waiting_level}", note, "Xem phiếu", page)
        if form.status == FormStatus.REJECTED:
            note = "Xem ý kiến trên phiếu, sửa rồi gửi lại."
            return Task("Phiếu đăng ký bị trả về", note, "Sửa phiếu", page, due_at)
        note = "Phiếu đang là bản nháp. Tải lên bảng điểm, ký rồi gửi."
        return Task("Gửi phiếu đăng ký đề tài", note, "Mở phiếu", page, due_at)

    def outline_task(self, deadlines: Mapping[DeadlineName, Deadline]) -> Task:
        due_at, form, page = (
            deadlines[DeadlineName.OUTLINE].due_at,
            self.outline,
            PAGES[StepName.OUTLINE],
        )
        if self.failed:
            return self.failed_task(deadlines[DeadlineName.REVISED_OUTLINE])
        if form and form.waiting_level:
            note = "Hệ thống gửi email cho bạn khi có kết quả."
            return Task(f"Đề cương đang chờ {form.waiting_level}", note, "Xem đề cương", page)
        if form and form.status == FormStatus.DONE:
            meeting, again = form.hearing.meeting, " lại" if form.hearing.number > 1 else ""
            note = f"Lịch họp: {show(meeting.at)}, {meeting.place}." if meeting.at else ""
            return Task(f"Đề cương chờ hội đồng xét{again}", note, "Xem đề cương", page)
        if form and form.status == FormStatus.REJECTED:
            note = "Xem ý kiến trên đề cương, sửa rồi gửi lại."
            return Task("Đề cương bị trả về", note, "Sửa đề cương", page, due_at)
        note = "Cần tệp .docx, tệp .pdf và kế hoạch thực hiện theo tuần."
        return Task("Nộp đề cương", note, "Mở đề cương", page, due_at)

    def failed_task(self, deadline: Deadline) -> Task:
        page = PAGES[StepName.OUTLINE]
        if self.minutes.allow_resubmit and not deadline.is_locked():
            note = "Hội đồng không thông qua nhưng cho sửa và nộp lại đề cương."
            return Task("Nộp lại đề cương", note, "Nộp lại đề cương", page, deadline.due_at)
        note = "Hội đồng không cho sửa và nộp lại đề cương."
        if self.minutes.allow_resubmit:
            note = "Đã qua hạn nộp lại đề cương."
        return Task("Hội đồng không thông qua đề cương", note, "Xem đề cương", page)

    def owes_revision(self, deadline: Deadline) -> bool:
        return (
            self.thesis is None
            and self.minutes is not None
            and self.minutes.conclusion == Conclusion.PASSED_WITH_CHANGES
            and not self.outline.has_changes()
            and not deadline.is_locked()
        )

    def extension_task(self, deadlines: Mapping[DeadlineName, Deadline]) -> Task | None:
        """SV còn phải nộp khóa luận: sửa đơn bị trả về, hoặc quá hạn nộp thì lập đơn."""
        deadline = deadlines.get(DeadlineName.EXTENSION)
        if deadline is None or deadline.is_locked():
            return None
        if self.extension and self.extension.status == FormStatus.REJECTED:
            note = "Xem ý kiến trên đơn, sửa rồi gửi lại."
            return Task("Đơn gia hạn bị trả về", note, "Sửa đơn", EXTENSION, deadline.due_at)
        if deadlines[DeadlineName.THESIS].is_locked():
            note = "Đã qua hạn nộp khóa luận. Đơn được đồng ý thì bạn nộp ở đợt báo cáo 2."
            return Task("Lập đơn gia hạn", note, "Lập đơn gia hạn", EXTENSION, deadline.due_at)
        return None

    def thesis_task(self, deadlines: Mapping[DeadlineName, Deadline]) -> Task:
        due_at, page = deadlines[DeadlineName.THESIS].due_at, PAGES[StepName.THESIS]
        number, revised = self.enrollment.round.number, deadlines[DeadlineName.REVISED_OUTLINE]
        extended = self.extension_task(deadlines)
        owes_thesis = self.thesis is None or self.thesis.scan is not None
        if extended and owes_thesis:
            return extended
        if self.owes_revision(revised):
            note = "Hội đồng thông qua đề cương nhưng yêu cầu chỉnh sửa theo góp ý."
            title, action = "Nộp đề cương đã chỉnh sửa", "Nộp bản đã chỉnh sửa"
            return Task(title, note, action, PAGES[StepName.OUTLINE], revised.due_at)
        if owes_thesis and deadlines[DeadlineName.THESIS].is_locked():
            return Task("Đã qua hạn nộp khóa luận", "", "Xem khóa luận", page, due_at)
        if self.thesis is None:
            note = f"Bạn thuộc đợt báo cáo {number}. Cần tệp .docx và tệp .pdf."
            return Task("Nộp khóa luận", note, "Nộp khóa luận", page, due_at)
        if self.thesis.scan is None:
            note = f"Bạn đã nộp lúc {show(self.thesis.submitted_at)}."
            return Task("Khóa luận chờ quét trùng lặp", note, "Xem khóa luận", page)
        note = f"Tỷ lệ trùng lặp {self.thesis.scan.percent}%. Sửa rồi nộp lại trong hạn."
        return Task("Kết quả quét chưa đạt", note, "Nộp lại khóa luận", page, due_at)

    def defence_task(self, deadlines: Mapping[DeadlineName, Deadline]) -> Task:
        council, page = self.council, PAGES[StepName.THESIS]
        if council is None:
            note = f"Khóa luận đạt kiểm tra trùng lặp, tỷ lệ {self.thesis.scan.percent}%."
            return Task("Khóa luận chờ hội đồng chấm", note, "Xem khóa luận", page)
        note = (
            f"Buổi bảo vệ: {show(council.meets_at)}, {council.place}." if council.meets_at else ""
        )
        return Task("Chờ kết quả bảo vệ", note, "Xem khóa luận", page)


def count_steps(progresses: Iterable[Progress]) -> dict[str, int]:
    counts = Counter(item.doing for item in progresses)
    return {name: counts[name] for name in (*DOING.values(), FINISHED)}
