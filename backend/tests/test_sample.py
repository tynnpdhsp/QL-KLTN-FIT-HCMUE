import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, make_url, text

from app.config import settings
from tests.conftest import create_database

DATABASE = "kltn_guard"
ADMIN = "quantri@truong.edu.vn"


@pytest.fixture
def url(database):
    create_database(DATABASE)
    address = make_url(settings.database_url).set(database=DATABASE)
    return address.render_as_string(hide_password=False)


def run(module, url, folder, *arguments):
    return subprocess.run(
        [sys.executable, "-m", module, *arguments],
        cwd=Path(__file__).parents[1],
        env={**os.environ, "DATABASE_URL": url, "STORAGE_DIR": str(folder), "SMTP_HOST": ""},
        capture_output=True,
        text=True,
        check=False,
    )


def query(url, statement):
    engine = create_engine(url)
    with engine.begin() as connection:
        reply = connection.execute(text(statement))
        rows = reply.scalars().all() if reply.returns_rows else None
    engine.dispose()
    return rows


def test_real_accounts_and_files_are_never_wiped(url, tmp_path):
    thesis = tmp_path / "khoa_luan.pdf"
    thesis.write_bytes(b"%PDF-")
    run("app.setup", url, tmp_path, "--name", "Lê Minh Quân", "--email", ADMIN)
    reply = run("sample", url, tmp_path)
    assert (reply.returncode, reply.stderr.strip()) == (
        1,
        f"Cơ sở dữ liệu đang có tài khoản {ADMIN}, không thuộc dữ liệu mẫu. "
        "Lệnh này xóa hết dữ liệu nên đã dừng, chưa xóa gì.",
    )
    assert query(url, 'SELECT "email" FROM "Người dùng"') == [ADMIN]
    assert thesis.exists()


@pytest.mark.parametrize("arguments", [(), ("--if-empty",)])
def test_tables_of_another_system_are_never_wiped(url, tmp_path, arguments):
    query(url, "CREATE TABLE khach_hang AS SELECT 'An' AS ten")
    reply = run("sample", url, tmp_path, *arguments)
    assert reply.returncode == 1
    assert "đang có bảng khach_hang, không thuộc dữ liệu mẫu" in reply.stderr
    assert query(url, "SELECT ten FROM khach_hang") == ["An"]


def test_sample_data_is_loaded_again_over_itself(url, tmp_path):
    for _ in range(2):
        reply = run("sample", url, tmp_path)
        assert reply.returncode == 0, reply.stderr
    [count] = query(url, 'SELECT count(*) FROM "Người dùng"')
    assert count > 40
    kept = run("sample", url, tmp_path, "--if-empty")
    assert (kept.returncode, "giữ nguyên" in kept.stdout) == (0, True)
