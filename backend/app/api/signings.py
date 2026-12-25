from datetime import datetime
from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel, StringConstraints

from app.api.deps import UserDep
from app.api.registrations import SignatureIn
from app.api.schemas import Out
from app.business.signing import PhoneSigning, SigningDesk

router = APIRouter(prefix="/signings", tags=["Ký trên điện thoại"])
desk = SigningDesk()


class SubjectIn(BaseModel):
    subject: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""


class SigningOut(Out):
    code: str
    expires_at: datetime


class SignerOut(Out):
    name: str
    subject: str


class SignatureOut(Out):
    signature: str | None


@router.post("", status_code=201, response_model=SigningOut)
def open_signing(body: SubjectIn, user: UserDep) -> PhoneSigning:
    return desk.open(user, body.subject)


@router.get("/{code}", response_model=SignatureOut)
def read_signature(code: str, user: UserDep) -> PhoneSigning:
    return desk.read_own(code, user)


@router.delete("/{code}", status_code=204)
def close_signing(code: str, user: UserDep) -> None:
    desk.close(code, user)


@router.get("/{code}/signer", response_model=SignerOut)
def read_signer(code: str) -> PhoneSigning:
    return desk.read_unused(code)


@router.put("/{code}/signature", status_code=204)
def send_signature(code: str, body: SignatureIn) -> None:
    desk.sign(code, body.signature)
