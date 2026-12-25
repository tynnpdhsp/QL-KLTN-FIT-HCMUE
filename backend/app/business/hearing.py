from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from app.business.clock import now
from app.business.printing import describe_meeting
from app.business.status import Conclusion, FormStatus, OutlineStage

if TYPE_CHECKING:
    from app.business.outline import Outline, OutlineMinutes
    from app.business.review import OutlineReview
    from app.business.user import User

STAGES = {
    Conclusion.PASSED: OutlineStage.PASSED,
    Conclusion.PASSED_WITH_CHANGES: OutlineStage.PASSED_WITH_CHANGES,
    Conclusion.FAILED: OutlineStage.FAILED,
}


@dataclass(frozen=True)
class Meeting:
    at: datetime | None
    place: str | None
    seats: Mapping[int, tuple[str, str]]

    @staticmethod
    def read(facts: Mapping[str, object]) -> Meeting:
        at = facts["at"]
        seats = {seat["id"]: (seat["name"], seat["duty"]) for seat in facts["members"]}
        return Meeting(datetime.fromisoformat(at) if at else None, facts["place"], seats)


@dataclass(frozen=True)
class Hearing:
    """Một lần hội đồng xét đề cương, từ lúc SV nộp tới lúc Chủ tịch đồng ý biên bản."""

    outline: Outline
    number: int
    minutes: OutlineMinutes | None
    written: Sequence[OutlineReview]
    after: datetime | None

    @property
    def is_over(self) -> bool:
        return self.minutes is not None and self.minutes.status == FormStatus.DONE

    @property
    def ended_at(self) -> datetime | None:
        return self.minutes.approvals[-1].at if self.is_over else None

    @property
    def conclusion(self) -> str | None:
        return self.minutes.conclusion if self.is_over else None

    @property
    def can_resubmit(self) -> bool:
        return self.conclusion == Conclusion.FAILED and bool(self.minutes.allow_resubmit)

    @property
    def meeting(self) -> Meeting:
        if self.is_over:
            return Meeting.read(self.minutes.facts()["meeting"])
        meeting = Meeting.read(describe_meeting(self.outline.council))
        is_stale = meeting.at and self.after and meeting.at <= self.after
        return Meeting(None, None, meeting.seats) if is_stale else meeting

    @property
    def submission(self) -> list[str | None]:
        outline = self.outline
        if self.number == 1:
            return [outline.docx, outline.pdf]
        return [outline.revised_docx, outline.revised_pdf]

    @property
    def source(self) -> list[str | None]:
        return self.minutes.facts()["source"] if self.is_over else self.submission

    @property
    def stage(self) -> OutlineStage:
        if self.is_over:
            return STAGES[Conclusion(self.conclusion)]
        if self.outline.council is None:
            return OutlineStage.UNASSIGNED
        return OutlineStage.WAITING if self.meeting.at else OutlineStage.UNSCHEDULED

    @property
    def reviews(self) -> list[OutlineReview]:
        seats = list(self.meeting.seats)
        signed = [form for form in self.written if form.status == FormStatus.DONE]
        counted = [form for form in signed if form.author_id in seats]
        return sorted(counted, key=lambda form: seats.index(form.author_id))

    def review_of(self, user: User) -> OutlineReview | None:
        return next((form for form in self.written if form.author_id == user.id), None)

    def is_heard(self) -> bool:
        at, minutes = self.meeting.at, self.minutes
        is_sent = minutes is not None and minutes.submitted_at is not None
        return is_sent or (at is not None and now() >= at)

    def has_begun(self) -> bool:
        is_written = self.minutes is not None and not self.minutes.is_blank()
        return self.is_heard() or is_written or bool(self.reviews)
