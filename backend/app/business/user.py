from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.business.base import Base, kind_of
from app.business.errors import Forbidden, Unauthorized
from app.business.status import RoleName, UserStatus
from app.infrastructure import security

if TYPE_CHECKING:
    from app.data.user import UserDB


class Role(Base):
    __tablename__ = "Vai trò"

    id: Mapped[int] = mapped_column("mã vai trò", primary_key=True)
    name: Mapped[str] = mapped_column("tên vai trò", String(50))


user_roles = Table(
    "Vai trò của người dùng",
    Base.metadata,
    Column("mã người dùng", ForeignKey("Người dùng.mã người dùng"), primary_key=True),
    Column("mã vai trò", ForeignKey("Vai trò.mã vai trò"), primary_key=True),
)


class User(Base):
    __tablename__ = "Người dùng"

    id: Mapped[int] = mapped_column("mã người dùng", primary_key=True)
    name: Mapped[str] = mapped_column("họ tên", String(100))
    email: Mapped[str] = mapped_column("email", String(255))
    phone: Mapped[str | None] = mapped_column("điện thoại", String(20))
    address: Mapped[str | None] = mapped_column("địa chỉ liên lạc", String(255))
    password_hash: Mapped[str] = mapped_column("mật khẩu đã băm", String(255))
    status: Mapped[str] = mapped_column("trạng thái", String(30))
    kind = column_property(
        kind_of("mã người dùng", id, {"SV": "student", "GV": "lecturer"}, "user")
    )
    roles: Mapped[list[Role]] = relationship(secondary=user_roles, order_by=Role.id)

    __mapper_args__ = {"polymorphic_on": "kind", "polymorphic_identity": "user"}

    @staticmethod
    def login(users: UserDB, email: str, password: str) -> User:
        user = users.read_by_email(email)
        if user is None or not security.check_password(user.password_hash, password):
            raise Unauthorized("Email hoặc mật khẩu không đúng.")
        if user.status == UserStatus.LOCKED:
            raise Forbidden("Tài khoản của bạn đã bị khóa.")
        return user

    def has_role(self, *names: RoleName) -> bool:
        return any(role.name in names for role in self.roles)


class Major(Base):
    __tablename__ = "Ngành"

    id: Mapped[int] = mapped_column("mã ngành", primary_key=True)
    name: Mapped[str] = mapped_column("tên ngành", String(100))


class Department(Base):
    __tablename__ = "Bộ môn"

    id: Mapped[int] = mapped_column("mã bộ môn", primary_key=True)
    name: Mapped[str] = mapped_column("tên bộ môn", String(150))


class Student(User):
    __tablename__ = "SV"

    id: Mapped[int] = mapped_column("mã người dùng", ForeignKey(User.id), primary_key=True)
    code: Mapped[str] = mapped_column("mã số", String(20))
    birthday: Mapped[date | None] = mapped_column("ngày sinh")
    birthplace: Mapped[str | None] = mapped_column("nơi sinh", String(100))
    course: Mapped[str] = mapped_column("khóa", String(10))
    class_name: Mapped[str] = mapped_column("lớp", String(20))
    program: Mapped[str] = mapped_column("hệ đào tạo", String(50))
    major_id: Mapped[int] = mapped_column("mã ngành", ForeignKey(Major.id))
    major: Mapped[Major] = relationship()

    __mapper_args__ = {"polymorphic_identity": "student"}


class Lecturer(User):
    __tablename__ = "GV"

    id: Mapped[int] = mapped_column("mã người dùng", ForeignKey(User.id), primary_key=True)
    title: Mapped[str | None] = mapped_column("học hàm", String(30))
    degree: Mapped[str | None] = mapped_column("học vị", String(30))
    workplace: Mapped[str | None] = mapped_column("đơn vị công tác", String(255))
    department_id: Mapped[int | None] = mapped_column("mã bộ môn", ForeignKey(Department.id))
    department: Mapped[Department | None] = relationship()

    __mapper_args__ = {"polymorphic_identity": "lecturer"}
