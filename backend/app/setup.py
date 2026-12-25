from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.business.status import RoleName
from app.business.user import Department, Major, Role, User
from app.infrastructure.database import SessionLocal, engine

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
