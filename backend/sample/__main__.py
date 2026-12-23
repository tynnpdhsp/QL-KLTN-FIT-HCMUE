import shutil
import sys

from sqlalchemy import inspect, select

from app.business.user import User
from app.config import ROOT, settings
from app.infrastructure.database import SessionLocal, engine
from sample.load import load
from sample.people import PASSWORD


def reset() -> None:
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        database = connection.connection.driver_connection
        database.execute("DROP SCHEMA public CASCADE")
        database.execute("CREATE SCHEMA public")
        for name in ("schema.sql", "constraints.sql"):
            database.execute((ROOT / "database" / name).read_text(encoding="utf-8"))
    shutil.rmtree(settings.storage_dir, ignore_errors=True)


def is_loaded() -> bool:
    with engine.connect() as connection:
        found = inspect(connection).has_table(User.__tablename__)
        return found and connection.scalar(select(User.id).limit(1)) is not None


if __name__ == "__main__":
    if "--if-empty" in sys.argv and is_loaded():
        print("Cơ sở dữ liệu đã có dữ liệu, giữ nguyên.")
    else:
        reset()
        with SessionLocal.begin() as session:
            load(session)
        print(f"Đã nạp dữ liệu mẫu. Mọi tài khoản có mật khẩu {PASSWORD}")
