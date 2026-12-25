import sys
from argparse import ArgumentParser

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.business.errors import BusinessError
from app.business.status import RoleName
from app.business.user import Account, Department, Major, Role, User
from app.data.log import EmailDB
from app.data.user import UserDB
from app.infrastructure.database import SessionLocal, create_tables, engine

MAJORS = ("Sư phạm Tin học", "Công nghệ Thông tin", "Công nghệ Giáo dục")
DEPARTMENTS = (
    "Khoa học Máy tính",
    "Hệ thống Thông tin và Mạng Truyền thông",
    "Phương pháp Giảng dạy Tin học",
    "Công nghệ Giáo dục",
)


def has_tables() -> bool:
    return inspect(engine).has_table(User.__tablename__)


def is_loaded() -> bool:
    if not has_tables():
        return False
    with SessionLocal() as session:
        return session.scalar(select(User.id).limit(1)) is not None


def add_catalogs(session: Session) -> None:
    for kind, names in ((Role, RoleName), (Major, MAJORS), (Department, DEPARTMENTS)):
        for name in names:
            session.add(kind(name=name))
            session.flush()


def install(session: Session, name: str, email: str) -> User:
    add_catalogs(session)
    users = UserDB(session)
    account = Account(name, email, users.read_roles([RoleName.ADMIN]))
    return User.add(users, EmailDB(session), account)


def main() -> None:
    parser = ArgumentParser(description="Cài hệ thống trống với một tài khoản Quản trị.")
    parser.add_argument("--name", required=True, help="họ và tên của Quản trị")
    parser.add_argument("--email", required=True, help="email đăng nhập của Quản trị")
    values = parser.parse_args()
    if is_loaded():
        sys.exit("Cơ sở dữ liệu đã có dữ liệu nên không cài lại.")
    if not has_tables():
        create_tables()
    try:
        with SessionLocal.begin() as session:
            admin = install(session, values.name, values.email)
    except BusinessError as error:
        sys.exit(error.message)
    print(f"Đã cài xong. Đặt mật khẩu cho Quản trị tại: {admin.password_link()}")


if __name__ == "__main__":
    main()
