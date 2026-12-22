from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.business.status import RoleName, UserStatus
from app.business.user import Department, Lecturer, Role, User


class UserDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def read_by_email(self, email: str) -> User | None:
        query = select(User).where(func.lower(User.email) == email.strip().lower())
        return self.session.scalars(query).one_or_none()

    def read_by_role(self, role: RoleName) -> Sequence[User]:
        query = (
            select(User)
            .where(User.roles.any(Role.name == role), User.status == UserStatus.ACTIVE)
            .order_by(User.id)
        )
        return self.session.scalars(query).all()

    def read_heads(self, department: Department) -> Sequence[User]:
        query = (
            select(Lecturer)
            .where(
                Lecturer.roles.any(Role.name == RoleName.DEPARTMENT),
                Lecturer.department_id == department.id,
                Lecturer.status == UserStatus.ACTIVE,
            )
            .order_by(Lecturer.id)
        )
        return self.session.scalars(query).all()


class DepartmentDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read_list(self) -> Sequence[Department]:
        return self.session.scalars(select(Department).order_by(Department.id)).all()
