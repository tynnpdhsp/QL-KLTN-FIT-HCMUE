from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import SessionDep, StudentDep
from app.api.forms import FormOut, show_form
from app.api.registrations import EnrollmentDep, SignatureIn
from app.business.extension import ExtensionRequest
from app.data.form import FormDB

router = APIRouter(prefix="/extensions", tags=["Gia hạn"])


class RequestIn(BaseModel):
    reason: str = ""


class StateOut(BaseModel):
    form: FormOut | None = None
    refusal: str | None = None


@router.get("/mine")
def read_mine(enrollment: EnrollmentDep, user: StudentDep, session: SessionDep) -> StateOut:
    forms = FormDB(session)
    form = forms.find_extension(enrollment)
    refusal = None if form else ExtensionRequest.refusal_for(enrollment)
    if refusal:
        return StateOut(refusal=refusal)
    return StateOut(form=show_form(form or ExtensionRequest.blank(enrollment), user, forms))


@router.put("/mine")
def save(
    body: RequestIn, enrollment: EnrollmentDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = ExtensionRequest.open(forms, enrollment)
    form.write(body.reason)
    forms.update(form)
    return show_form(form, user, forms)


@router.post("/mine/submit")
def submit(
    body: SignatureIn, enrollment: EnrollmentDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = ExtensionRequest.open(forms, enrollment)
    form.submit(forms, body.signature)
    return show_form(form, user, forms)
