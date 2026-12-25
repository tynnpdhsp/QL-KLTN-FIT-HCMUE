from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from typing import TYPE_CHECKING, Self

from sqlalchemy import Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.business.base import Base, kind_of
from app.business.clock import now, today
from app.business.errors import Forbidden, Invalid, Refused, Unauthorized
from app.business.log import ActivityLog, Email
from app.business.status import Degree, RoleName, Title, UserStatus
from app.business.text import fold, need, optional, sentence
from app.config import settings
from app.infrastructure import security

if TYPE_CHECKING:
    from app.data.log import ActivityLogDB, EmailDB
    from app.data.user import CategoryDB, UserDB

EMAIL = re.compile(r"[\w.%+-]+@[\w-]+(\.[\w-]+)+", re.ASCII)
PHONE = re.compile(r"[\d +().-]+", re.ASCII)
MIN_PASSWORD = 8
NO_PASSWORD = ""
RESET = "Đặt lại mật khẩu"
RESET_PAUSE = timedelta(minutes=5)
LOCKED = "Tài khoản của bạn đã bị khóa."


@dataclass(frozen=True)
class Study:
    code: str = ""
    major: Major | None = None
    course: str = ""
    class_name: str = ""
    program: str = ""


@dataclass(frozen=True)
class Work:
    title: str | None = None
    degree: str | None = None
    workplace: str | None = None
    department: Department | None = None


@dataclass(frozen=True)
class Account:
    name: str
    email: str
    roles: Sequence[Role]
    study: Study = Study()
    work: Work = Work()

    @property
    def role_names(self) -> set[str]:
        return {role.name for role in self.roles}


@dataclass(frozen=True)
class Profile:
    email: str
    phone: str | None = None
    address: str | None = None
    birthday: date | None = None
    birthplace: str | None = None
    title: str | None = None
    degree: str | None = None
    workplace: str | None = None


def check_email(text: str) -> str:
    email = need(text, "email", 255).lower()
    if not EMAIL.fullmatch(email):
        raise Invalid("Email không hợp lệ.")
    return email


def pick(kind: type[StrEnum], text: str | None, label: str) -> str | None:
    value = fold(text).replace("sỹ", "sĩ")
    found = next((item for item in kind if fold(item) == value), None)
    if value and found is None:
        raise Invalid(f"{sentence(label)} phải là {' hoặc '.join(kind)}.")
    return found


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
        if user.is_locked():
            raise Forbidden(LOCKED)
        return user

    @staticmethod
    def search(users: UserDB) -> Sequence[User]:
        return users.read_list()

    @staticmethod
    def add(users: UserDB, emails: EmailDB, account: Account) -> User:
        kind = User.kind_for(account) or User
        user = kind(status=UserStatus.ACTIVE, password_hash=NO_PASSWORD)
        user.fill(users, account)
        if not users.add(user):
            raise Refused("Email hoặc mã số SV này đã có tài khoản.")
        user.invite(emails)
        return user

    @staticmethod
    def kind_for(account: Account) -> type[Student] | type[Lecturer] | None:
        names = account.role_names
        if RoleName.STUDENT in names:
            return Student
        return Lecturer if RoleName.LECTURER in names else None

    def has_role(self, *names: RoleName) -> bool:
        return any(role.name in names for role in self.roles)

    def is_locked(self) -> bool:
        return self.status == UserStatus.LOCKED

    def is_activated(self) -> bool:
        return self.password_hash != NO_PASSWORD

    def edit(
        self,
        users: UserDB,
        emails: EmailDB,
        logs: ActivityLogDB,
        editor: User,
        account: Account,
    ) -> User:
        if editor.id == self.id and self.loses(RoleName.ADMIN, account):
            raise Refused("Bạn không gỡ được vai trò Quản trị của mình.")
        before, address = self.traits(), self.email
        self.fill(users, account)
        part = self.missing_part(users, account)
        users.update(self)
        self.log_changes(logs, editor, before)
        if self.email != address and not self.is_activated():
            self.invite(emails)
        return users.extend(self, part) if part else self

    def loses(self, role: RoleName, account: Account) -> bool:
        return self.has_role(role) and role not in account.role_names

    def fill(self, users: UserDB, account: Account) -> None:
        self.check_roles(account)
        name = need(account.name, "họ và tên", 100)
        self.set_email(users, account.email)
        self.name, self.roles = name, sorted(account.roles, key=lambda role: role.id)

    def missing_part(self, users: UserDB, account: Account) -> Student | Lecturer | None:
        kind = User.kind_for(account)
        if kind is None or isinstance(self, kind):
            return None
        part = kind()
        part.set_details(users, account)
        return part

    def check_roles(self, account: Account) -> None:
        names = account.role_names
        if not names:
            raise Invalid("Hãy chọn ít nhất một vai trò.")
        if {RoleName.STUDENT, RoleName.LECTURER} <= names:
            raise Invalid("Một tài khoản không giữ cả vai trò SV và GV.")
        heads = RoleName.LECTURER in names and account.work.department is not None
        if RoleName.DEPARTMENT in names and not heads:
            raise Invalid("Vai trò Bộ môn chỉ gán được cho GV đã có bộ môn.")

    def set_email(self, users: UserDB, text: str) -> None:
        email = check_email(text)
        if users.has_email(email, self):
            raise Refused("Email này đã có tài khoản.")
        self.email = email

    def lock(self, users: UserDB, logs: ActivityLogDB, editor: User, locked: bool) -> None:
        if editor.id == self.id:
            raise Refused("Bạn không khóa được tài khoản của mình.")
        before = self.traits()
        self.status = UserStatus.LOCKED if locked else UserStatus.ACTIVE
        users.update(self)
        self.log_changes(logs, editor, before)

    def update_profile(self, users: UserDB, logs: ActivityLogDB, profile: Profile) -> None:
        phone = optional(profile.phone, "điện thoại", 20)
        if phone and not PHONE.fullmatch(phone):
            raise Invalid("Số điện thoại không hợp lệ.")
        address = optional(profile.address, "địa chỉ liên lạc", 255)
        self.set_email(users, profile.email)
        self.phone, self.address = phone, address
        users.update(self)

    def traits(self) -> dict[str, str | None]:
        roles = ", ".join(role.name for role in self.roles)
        return {"vai trò": roles, "trạng thái tài khoản": self.status}

    def log_changes(self, logs: ActivityLogDB, editor: User, before: dict[str, str | None]) -> None:
        after = self.traits()
        for trait, old in before.items():
            if old != after[trait]:
                change = f"từ {old or 'không có'} thành {after[trait] or 'không có'}"
                content = f"{self.name}, {self.email}: {change}"
                ActivityLog.write(logs, editor, f"Đổi {trait}", content)

    def set_password(self, users: UserDB, password: str) -> None:
        if len(password) < MIN_PASSWORD:
            raise Invalid(f"Mật khẩu phải có ít nhất {MIN_PASSWORD} ký tự.")
        self.password_hash = security.hash_password(password)
        users.update(self)

    def invite(self, emails: EmailDB) -> None:
        text = (
            "Khoa đã tạo cho bạn một tài khoản trên hệ thống quản lý khóa luận tốt nghiệp. "
            f"Bạn đăng nhập bằng email {self.email}."
        )
        self.mail_link(emails, "Đặt mật khẩu cho tài khoản mới", text)

    @staticmethod
    def forgot(users: UserDB, emails: EmailDB, email: str) -> None:
        user = users.read_by_email(email)
        if user is None or user.is_locked():
            return
        if emails.has_recent(user, RESET, now() - RESET_PAUSE):
            return
        text = "Bạn vừa yêu cầu đặt lại mật khẩu. Nếu bạn không yêu cầu thì bỏ qua email này."
        user.mail_link(emails, RESET, text)

    def link_mark(self) -> str:
        return security.make_mark(self.email, self.password_hash)

    def password_link(self) -> str:
        token = security.make_link(self.id, self.link_mark())
        return f"{settings.site_url}/set-password?token={token}"

    def mail_link(self, emails: EmailDB, subject: str, text: str) -> None:
        body = (
            f"Chào {self.name},\n\n{text}\n\nĐặt mật khẩu tại: {self.password_link()}\n\n"
            f"Đường dẫn dùng được một lần, trong {security.LINK_DAYS} ngày. "
            "Quá hạn thì chọn Quên mật khẩu ở trang đăng nhập để nhận đường dẫn khác."
        )
        Email.send(emails, self, subject, body)

    @staticmethod
    def read_link(users: UserDB, token: str) -> User:
        user_id, mark = security.read_link(token) or (0, "")
        user = users.find(user_id)
        if user is None or user.link_mark() != mark:
            raise Refused("Đường dẫn này không còn dùng được.")
        if user.is_locked():
            raise Forbidden(LOCKED)
        return user


class Category:
    LABEL = ""
    LIMIT = 100

    @classmethod
    def add(cls, categories: CategoryDB[Self], name: str) -> Self:
        item = cls(name=cls.check_name(categories, name))
        categories.add(item)
        return item

    def rename(self, categories: CategoryDB[Self], name: str) -> None:
        self.name = self.check_name(categories, name, self)
        categories.update(self)

    @classmethod
    def check_name(cls, categories: CategoryDB[Self], text: str, own: Self | None = None) -> str:
        name = need(text, f"tên {cls.LABEL}", cls.LIMIT)
        others = (item for item in categories.read_list() if item is not own)
        if fold(name) in [fold(item.name) for item in others]:
            raise Refused(f"{sentence(cls.LABEL)} này đã có trong danh mục.")
        return name


class Major(Category, Base):
    __tablename__ = "Ngành"

    LABEL = "ngành"

    id: Mapped[int] = mapped_column("mã ngành", primary_key=True)
    name: Mapped[str] = mapped_column("tên ngành", String(100))


class Department(Category, Base):
    __tablename__ = "Bộ môn"

    LABEL = "bộ môn"
    LIMIT = 150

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

    def check_roles(self, account: Account) -> None:
        super().check_roles(account)
        if self.id and RoleName.LECTURER in account.role_names:
            raise Invalid("Tài khoản của SV không gán được vai trò GV.")

    def fill(self, users: UserDB, account: Account) -> None:
        super().fill(users, account)
        self.set_details(users, account)

    def set_details(self, users: UserDB, account: Account) -> None:
        study = account.study
        code = need(study.code, "mã số SV", 20)
        if study.major is None:
            raise Invalid("Hãy chọn ngành.")
        course = need(study.course, "khóa", 10)
        class_name = need(study.class_name, "lớp", 20)
        program = need(study.program, "hệ đào tạo", 50)
        if users.has_code(code, self):
            raise Refused("Mã số SV này đã có tài khoản.")
        self.code, self.course, self.class_name, self.program = code, course, class_name, program
        self.major, self.major_id = study.major, study.major.id

    def update_profile(self, users: UserDB, logs: ActivityLogDB, profile: Profile) -> None:
        birthplace = optional(profile.birthplace, "nơi sinh", 100)
        if profile.birthday and not date(1900, 1, 1) <= profile.birthday < today():
            raise Invalid("Ngày sinh không hợp lệ.")
        super().update_profile(users, logs, profile)
        self.birthday, self.birthplace = profile.birthday, birthplace
        users.update(self)


class Lecturer(User):
    __tablename__ = "GV"

    id: Mapped[int] = mapped_column("mã người dùng", ForeignKey(User.id), primary_key=True)
    title: Mapped[str | None] = mapped_column("học hàm", String(30))
    degree: Mapped[str | None] = mapped_column("học vị", String(30))
    workplace: Mapped[str | None] = mapped_column("đơn vị công tác", String(255))
    department_id: Mapped[int | None] = mapped_column("mã bộ môn", ForeignKey(Department.id))
    department: Mapped[Department | None] = relationship()

    __mapper_args__ = {"polymorphic_identity": "lecturer"}

    def check_roles(self, account: Account) -> None:
        super().check_roles(account)
        if self.id and RoleName.STUDENT in account.role_names:
            raise Invalid("Tài khoản của GV không gán được vai trò SV.")

    def fill(self, users: UserDB, account: Account) -> None:
        super().fill(users, account)
        self.set_details(users, account)

    def set_details(self, users: UserDB, account: Account) -> None:
        work = account.work
        self.set_rank(work.title, work.degree, work.workplace)
        self.department = work.department
        self.department_id = work.department.id if work.department else None

    def set_rank(self, title: str | None, degree: str | None, workplace: str | None) -> None:
        self.title = pick(Title, title, "học hàm")
        self.degree = pick(Degree, degree, "học vị")
        self.workplace = optional(workplace, "đơn vị công tác", 255)

    def update_profile(self, users: UserDB, logs: ActivityLogDB, profile: Profile) -> None:
        before = self.traits()
        super().update_profile(users, logs, profile)
        self.set_rank(profile.title, profile.degree, profile.workplace)
        users.update(self)
        self.log_changes(logs, self, before)

    def traits(self) -> dict[str, str | None]:
        return {**super().traits(), "học hàm": self.title, "học vị": self.degree}
