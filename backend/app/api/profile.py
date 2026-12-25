from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import SessionDep, require
from app.api.users import UserOut, show
from app.business.status import RoleName
from app.business.user import Profile, Student, User
from app.data.log import ActivityLogDB
from app.data.user import UserDB

router = APIRouter(prefix="/profile", tags=["Thông tin cá nhân"])
OwnerDep = Annotated[User, Depends(require(RoleName.STUDENT, RoleName.LECTURER))]


class ProfileIn(BaseModel):
    email: str = ""
    phone: str | None = None
    address: str | None = None
    birthday: date | None = None
    birthplace: str | None = None
    title: str | None = None
    degree: str | None = None
    workplace: str | None = None


class ProfileOut(UserOut):
    address: str | None
    birthday: date | None
    birthplace: str | None


def show_profile(user: User) -> ProfileOut:
    own = {"address": user.address, "birthday": None, "birthplace": None}
    if isinstance(user, Student):
        own |= {"birthday": user.birthday, "birthplace": user.birthplace}
    return ProfileOut(**show(user).model_dump(), **own)


@router.get("")
def read_profile(user: OwnerDep) -> ProfileOut:
    return show_profile(user)


@router.put("")
def save_profile(body: ProfileIn, user: OwnerDep, session: SessionDep) -> ProfileOut:
    user.update_profile(UserDB(session), ActivityLogDB(session), Profile(**body.model_dump()))
    return show_profile(user)
