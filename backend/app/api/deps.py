from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Cookie, Depends
from sqlalchemy.orm import Session

from app.business.errors import Forbidden, Unauthorized
from app.business.status import RoleName
from app.business.user import Lecturer, Student, User
from app.data.user import UserDB
from app.infrastructure import security
from app.infrastructure.database import SessionLocal

COOKIE = "kltn_session"


def get_session() -> Iterator[Session]:
    with SessionLocal.begin() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session, scope="function")]


def get_user(
    session: SessionDep, token: Annotated[str | None, Cookie(alias=COOKIE)] = None
) -> User:
    user_id = security.read_token(token) if token else None
    user = UserDB(session).find(user_id) if user_id else None
    if user is None or user.is_locked():
        raise Unauthorized("Bạn cần đăng nhập.")
    return user


UserDep = Annotated[User, Depends(get_user)]


def require(*roles: RoleName) -> Callable[[User], User]:
    def check(user: UserDep) -> User:
        if not user.has_role(*roles):
            raise Forbidden
        return user

    return check


AdminDep = Annotated[User, Depends(require(RoleName.ADMIN))]
StudentDep = Annotated[Student, Depends(require(RoleName.STUDENT))]
LecturerDep = Annotated[Lecturer, Depends(require(RoleName.LECTURER))]
