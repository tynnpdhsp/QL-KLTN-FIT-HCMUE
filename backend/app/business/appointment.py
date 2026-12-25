from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

from app.business.clock import now
from app.business.council import OutlineCouncil
from app.business.period import Enrollment, Period
from app.business.user import User

if TYPE_CHECKING:
    from app.data.council import CouncilDB
    from app.data.form import FormDB


@dataclass
class Appointment:
    council: str
    at: datetime
    place: str
    duty: str | None = None
    cases: list[Enrollment] = field(default_factory=list)

    @property
    def is_over(self) -> bool:
        return now() >= self.at

    @staticmethod
    def search(
        councils: CouncilDB, forms: FormDB, period: Period, viewer: User, own: Sequence[Enrollment]
    ) -> list[Appointment]:
        found: dict[tuple[str, datetime, str], Appointment] = {}

        def note(
            council: str, at: datetime, place: str, duty: str | None, *cases: Enrollment
        ) -> None:
            item = found.setdefault((council, at, place), Appointment(council, at, place))
            item.duty = item.duty or duty
            item.cases += [case for case in cases if case not in item.cases]

        for council in councils.read_seated(period, viewer):
            if council.meets_at:
                note(council.NAME, council.meets_at, council.place, council.duty_of(viewer))
        related = {*forms.read_assigned(period, viewer), *forms.read_guided(period, own)}
        for outline in sorted(related, key=lambda item: item.id):
            for hearing in outline.hearings:
                meeting = hearing.meeting
                _, duty = meeting.seats.get(viewer.id, (None, None))
                if meeting.at and (duty or outline.enrollment in own):
                    case = outline.enrollment
                    note(OutlineCouncil.NAME, meeting.at, meeting.place, duty, case)
        for council in councils.read_defences(period, viewer):
            duty, case = council.duty_of(viewer), council.thesis.enrollment
            note(council.NAME, council.meets_at, council.place, duty, case)
        coming = [item for item in found.values() if not item.is_over]
        past = [item for item in found.values() if item.is_over]
        return sorted(coming, key=lambda item: item.at) + sorted(
            past, key=lambda item: item.at, reverse=True
        )
