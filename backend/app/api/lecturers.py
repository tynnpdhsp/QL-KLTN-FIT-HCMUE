from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import SessionDep, require
from app.api.schemas import LecturerOut
from app.business.status import RoleName
from app.business.user import Lecturer, User
from app.data.user import UserDB

router = APIRouter(prefix="/lecturers", tags=["GV"])
ViewerDep = Annotated[User, Depends(require(RoleName.LECTURER, RoleName.ADMIN))]


@router.get("", response_model=list[LecturerOut])
def read_lecturers(user: ViewerDep, session: SessionDep) -> Sequence[Lecturer]:
    return UserDB(session).read_lecturers()
