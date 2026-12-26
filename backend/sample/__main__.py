import shutil
import sys

from sqlalchemy import inspect, select

from app.business.user import User
from app.config import settings
from app.infrastructure.database import SessionLocal, create_tables, engine, run_sql
from app.setup import has_tables, is_loaded
from sample.load import load
from sample.people import DOMAIN, PASSWORD


def reset() -> None:
    run_sql("DROP SCHEMA public CASCADE", "CREATE SCHEMA public")
    create_tables()
    shutil.rmtree(settings.storage_dir, ignore_errors=True)


def find_real_data() -> str | None:
    if not has_tables():
        others = inspect(engine).get_table_names()
        return f"bảng {others[0]}" if others else None
    query = select(User.email).where(User.email.not_like(f"%{DOMAIN}")).limit(1)
    with SessionLocal() as session:
        email = session.scalar(query)
    return f"tài khoản {email}" if email else None


def main() -> None:
    if "--if-empty" in sys.argv and is_loaded():
        print("Cơ sở dữ liệu đã có dữ liệu, giữ nguyên.")
        return
    found = find_real_data()
    if found:
        sys.exit(
            f"Cơ sở dữ liệu đang có {found}, không thuộc dữ liệu mẫu. "
            "Lệnh này xóa hết dữ liệu nên đã dừng, chưa xóa gì."
        )
    reset()
    with SessionLocal.begin() as session:
        load(session)
    print(f"Đã nạp dữ liệu mẫu. Mật khẩu của các tài khoản là {PASSWORD}")


if __name__ == "__main__":
    main()
