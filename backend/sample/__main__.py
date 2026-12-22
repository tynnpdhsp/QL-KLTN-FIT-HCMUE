import shutil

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


if __name__ == "__main__":
    reset()
    with SessionLocal.begin() as session:
        load(session)
    print(f"Đã nạp dữ liệu mẫu. Mọi tài khoản có mật khẩu {PASSWORD}")
