import shutil
import sys

from app.config import settings
from app.infrastructure.database import SessionLocal, create_tables, run_sql
from app.setup import is_loaded
from sample.load import load
from sample.people import PASSWORD


def reset() -> None:
    run_sql("DROP SCHEMA public CASCADE", "CREATE SCHEMA public")
    create_tables()
    shutil.rmtree(settings.storage_dir, ignore_errors=True)


if __name__ == "__main__":
    if "--if-empty" in sys.argv and is_loaded():
        print("Cơ sở dữ liệu đã có dữ liệu, giữ nguyên.")
    else:
        reset()
        with SessionLocal.begin() as session:
            load(session)
        print(f"Đã nạp dữ liệu mẫu. Mật khẩu của các tài khoản là {PASSWORD}")
