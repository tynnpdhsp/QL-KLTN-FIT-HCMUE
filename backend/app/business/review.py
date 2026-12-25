from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import TextList
from app.business.clock import today
from app.business.errors import Invalid, Refused
from app.business.form import Form
from app.business.hearing import Hearing
from app.business.outline import Outline
from app.business.period import Enrollment
from app.business.printing import print_guides, print_rank, print_student, spell
from app.business.status import Conclusion, FormStatus, RoleName
from app.business.user import User

if TYPE_CHECKING:
    from app.data.form import FormDB

REMARKS = 8


class OutlineReview(Form):
    __tablename__ = "Phiếu nhận xét đề cương"

    CODE = "Mẫu 2.2"
    NAME = "Phiếu nhận xét đề cương"
    TITLE = "Phiếu nhận xét đề cương khóa luận tốt nghiệp"
    TEMPLATE = "mau_2_2.docx"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(Form.id), primary_key=True)
    remarks: Mapped[list[str] | None] = mapped_column("nhận xét về nội dung", TextList)
    other: Mapped[str | None] = mapped_column("ý kiến khác")
    title_opinion: Mapped[str | None] = mapped_column("kết luận về tên đề tài")
    conclusion: Mapped[str | None] = mapped_column("kết luận về nội dung")
    outline_id: Mapped[int] = mapped_column("mã đề cương", ForeignKey(Outline.id))
    outline: Mapped[Outline] = relationship(foreign_keys=[outline_id])

    __mapper_args__ = {
        "polymorphic_identity": "outline_review",
        "inherit_condition": id == Form.id,
    }

    @staticmethod
    def blank(outline: Outline, reviewer: User) -> OutlineReview:
        return OutlineReview(
            created_on=today(),
            status=FormStatus.DRAFT,
            author=reviewer,
            outline=outline,
            remarks=[""] * REMARKS,
        )

    @staticmethod
    def open(forms: FormDB, outline: Outline, reviewer: User) -> OutlineReview:
        outline.enrollment.period.check_open()
        forms.lock_outline(outline)
        hearing = outline.hearing
        if hearing.is_over:
            raise Refused("Chủ tịch đã đồng ý biên bản nên không sửa được phiếu nhận xét.")
        form = hearing.review_of(reviewer)
        if form is None:
            form = OutlineReview.blank(outline, reviewer)
            forms.add_record(form)
        return form

    @property
    def enrollment(self) -> Enrollment:
        return self.outline.enrollment

    @property
    def hearing(self) -> Hearing:
        hearings = self.outline.hearings
        return next((item for item in hearings if self in item.written), hearings[-1])

    def people(self) -> list[User]:
        return [self.author]

    def own_facts(self) -> dict[str, object]:
        name, workplace = print_rank(self.author), self.author.workplace
        return {"reviewer": {"name": name, "workplace": workplace}}

    def concerns(self, user: User) -> bool:
        if user.has_role(RoleName.ADMIN):
            return True
        hearing = self.hearing
        if self not in hearing.reviews:
            return False
        is_own = hearing.is_over and user.id == self.enrollment.student_id
        is_guide = user in self.guides().values()
        return (
            is_own or is_guide or user.id in hearing.meeting.seats or user in self.outline.holders()
        )

    def write(
        self,
        remarks: Iterable[str] = (),
        other: str = "",
        title_opinion: str = "",
        conclusion: Conclusion | None = None,
    ) -> None:
        texts = [text.strip() for text in remarks][:REMARKS]
        self.remarks = texts + [""] * (REMARKS - len(texts))
        self.other, self.title_opinion = other.strip(), title_opinion.strip()
        self.conclusion = conclusion

    def check_editable(self) -> None:
        if self.status == FormStatus.DONE:
            raise Refused("Phiếu đã ký. Bạn sửa rồi ký lại.")

    def check_content(self, forms: FormDB) -> None:
        if not all([*self.remarks, self.title_opinion, self.conclusion]):
            raise Invalid("Hãy nhập đủ các mục của phiếu nhận xét.")

    def seal(self, forms: FormDB, signature: str | None) -> None:
        self.check_content(forms)
        self.sign_own(forms, signature)
        self.complete(forms)
        forms.update(self)

    def printed(self) -> dict[str, object]:
        [signed] = self.current_signatures()
        return {
            "student": print_student(self.enrollment.student),
            "topic": self.chosen_topic.title,
            "guide": print_guides(self.guides().values()),
            **self.own_facts(),
            "remarks": [text.splitlines() for text in self.remarks],
            "other": (self.other or "").splitlines(),
            "title_opinion": self.title_opinion,
            "conclusion": self.conclusion,
            "signed": {
                "day": spell(signed.signed_at.date()),
                "signature": signed.image,
                "name": self.author.name,
            },
        }
