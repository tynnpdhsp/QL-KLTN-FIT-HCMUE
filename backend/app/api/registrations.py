from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile
from pydantic import BaseModel

from app.api.deps import SessionDep, require
from app.api.forms import FormOut, show_form
from app.business.errors import Missing
from app.business.period import Enrollment
from app.business.registration import Registration
from app.business.status import RoleName
from app.business.user import Student
from app.data.form import FormDB
from app.data.period import EnrollmentDB, PeriodDB
from app.data.topic import TopicDB
from app.infrastructure import storage

router = APIRouter(prefix="/registrations", tags=["Đăng ký đề tài"])
StudentDep = Annotated[Student, Depends(require(RoleName.STUDENT))]


def read_enrollment(user: StudentDep, session: SessionDep) -> Enrollment:
    return EnrollmentDB(session).read_of(PeriodDB(session).current(), user)


EnrollmentDep = Annotated[Enrollment, Depends(read_enrollment)]


def read_registration(enrollment: EnrollmentDep) -> Registration:
    if enrollment.registration is None:
        raise Missing("Bạn chưa đăng ký đề tài.")
    return enrollment.registration


RegistrationDep = Annotated[Registration, Depends(read_registration)]


class TopicIn(BaseModel):
    topic_id: int


class SignatureIn(BaseModel):
    signature: str | None = None


@router.get("/mine")
def read_mine(enrollment: EnrollmentDep, user: StudentDep, session: SessionDep) -> FormOut | None:
    form = enrollment.registration
    return show_form(form, user, FormDB(session)) if form else None


@router.post("", status_code=201)
def create(
    body: TopicIn, enrollment: EnrollmentDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = Registration.create(forms, enrollment, TopicDB(session).read(body.topic_id))
    return show_form(form, user, forms)


@router.put("/mine")
def change_topic(
    body: TopicIn, form: RegistrationDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form.choose(forms, TopicDB(session).read(body.topic_id))
    forms.update(form)
    return show_form(form, user, forms)


@router.put("/mine/transcript")
def attach_transcript(
    file: UploadFile, form: RegistrationDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form.check_editable()
    form.attach(storage.save(file, ["pdf", "jpg", "png"], form.enrollment.period.max_file_mb or 20))
    forms.update(form)
    return show_form(form, user, forms)


@router.post("/mine/submit")
def submit(
    body: SignatureIn, form: RegistrationDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form.submit(forms, body.signature)
    return show_form(form, user, forms)
