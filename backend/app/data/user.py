from collections.abc import Iterable, Sequence

from sqlalchemy import func, insert, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectin_polymorphic, selectinload

from app.business.errors import Missing
from app.business.status import RoleName, UserStatus
from app.business.text import name_order
from app.business.user import Department, Lecturer, Major, Role, Student, User


class UserDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def read(self, user_id: int) -> User:
        user = self.find(user_id)
        if user is None:
            raise Missing("Không tìm thấy tài khoản.")
        return user

    def read_by_email(self, email: str) -> User | None:
        query = select(User).where(func.lower(User.email) == email.strip().lower())
        return self.session.scalars(query).one_or_none()

    def read_list(self) -> Sequence[User]:
        query = select(User).options(
            selectin_polymorphic(User, [Student, Lecturer]),
            selectinload(User.roles),
            selectinload(Student.major),
            selectinload(Lecturer.department),
        )
        return sorted(self.session.scalars(query), key=lambda user: name_order(user.name))

    def read_roles(self, names: Iterable[RoleName]) -> Sequence[Role]:
        query = select(Role).where(Role.name.in_(names)).order_by(Role.id)
        return self.session.scalars(query).all()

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

    def read_lecturer(self, lecturer_id: int) -> Lecturer:
        lecturer = self.session.get(Lecturer, lecturer_id)
        if lecturer is None:
            raise Missing("Không tìm thấy GV.")
        return lecturer

    def read_lecturers(self) -> Sequence[Lecturer]:
        query = (
            select(Lecturer)
            .where(
                Lecturer.roles.any(Role.name == RoleName.LECTURER),
                Lecturer.status == UserStatus.ACTIVE,
            )
            .options(selectinload(Lecturer.department))
        )
        return sorted(self.session.scalars(query), key=lambda person: name_order(person.name))

    def find_student(self, code: str) -> Student | None:
        return self.session.scalars(select(Student).where(Student.code == code)).one_or_none()

    def has_email(self, email: str, own: User) -> bool:
        found = self.read_by_email(email)
        return found is not None and found.id != own.id

    def has_code(self, code: str, own: Student) -> bool:
        found = self.find_student(code)
        return found is not None and found.id != own.id

    def add(self, user: User) -> bool:
        try:
            with self.session.begin_nested():
                self.session.add(user)
        except IntegrityError:
            return False
        return True

    def update(self, user: User) -> None:
        self.session.flush()

    def extend(self, user: User, part: Student | Lecturer) -> User:
        mapper = inspect(type(part))
        values = {
            column: getattr(part, mapper.get_property_by_column(column).key)
            for column in mapper.local_table.columns
            if not column.primary_key
        }
        [key] = mapper.local_table.primary_key
        self.session.execute(insert(mapper.local_table).values({key: user.id, **values}))
        self.session.expunge(user)
        return self.read(user.id)


class CategoryDB[T: (Major, Department)]:
    kind: type[T]

    def __init__(self, session: Session) -> None:
        self.session = session

    def read(self, category_id: int) -> T:
        found = self.session.get(self.kind, category_id)
        if found is None:
            raise Missing(f"Không tìm thấy {self.kind.LABEL}.")
        return found

    def read_list(self) -> Sequence[T]:
        return self.session.scalars(select(self.kind).order_by(self.kind.id)).all()

    def add(self, category: T) -> None:
        self.session.add(category)
        self.session.flush()

    def update(self, category: T) -> None:
        self.session.flush()


class MajorDB(CategoryDB[Major]):
    kind = Major


class DepartmentDB(CategoryDB[Department]):
    kind = Department
