import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import make_url, text

from app.config import settings
from app.setup import DEPARTMENTS, MAJORS, install
from tests.conftest import create_database
from tests.test_auth import login
from tests.test_passwords import NEW, sent, set_by_link, token_in
from tests.test_registrations import MINE, attach
from tests.test_rosters import GV, SV, lecturer, send, student, workbook
from tests.test_rosters import LECTURER_COLUMNS as GV_COLUMNS
from tests.test_users import save

SETUP_DATABASE = "kltn_setup"
TABLES = ("Người dùng", "Vai trò", "Ngành", "Bộ môn", "Đợt khóa luận", "Mức quy định")


@pytest.fixture
def empty(session):
    names = ", ".join(f'"{name}"' for name in TABLES)
    session.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    session.expire_all()
    return session


def open_account(client, email):
    account = email.recipient.email.removesuffix("@fit.test")
    assert set_by_link(client, token_in(email)).status_code == 204
    assert login(client, account, NEW).status_code == 200


def test_one_admin_opens_a_period_from_nothing(client, client_as, empty, sample_file, ink):
    install(empty, "Lê Minh Quân", "quantri@fit.test")
    open_account(client, sent(empty)[0])
    admin = client_as("quantri")
    assert admin.get("/api/home").json()["cards"] == []
    assert [item["name"] for item in admin.get("/api/majors").json()] == list(MAJORS)
    assert [item["name"] for item in admin.get("/api/departments").json()] == list(DEPARTMENTS)

    lecturers = workbook(lecturer(1), lecturer(2), head=GV_COLUMNS)
    assert send(admin, GV, lecturers).json() == {"added": 2, "failed": []}
    students = workbook(student(1), student(2), student(3, Email="sai"))
    report = send(admin, SV, students).json()
    assert (report["added"], [item["row"] for item in report["failed"]]) == (2, [4])
    for email in sent(empty)[1:]:
        open_account(client, email)
    save(admin, "giangvien2@fit.test", roles=["GV", "Bộ môn"])

    quotas = [{"rank": rank, "max_students": 3} for rank in ("Thạc sĩ", "Tiến sĩ")]
    quotas += [{"rank": rank, "max_students": 9} for rank in ("Phó giáo sư", "Giáo sư")]
    levels = {"quotas": quotas, "max_paid_topics": 5, "pass_score": 4}
    assert admin.post("/api/regulations", json=levels).status_code == 200
    period = admin.post("/api/periods", json={"start_year": 2027}).json()
    path = f"/api/periods/{period['id']}/students/import"
    report = send(admin, path, students).json()
    assert (report["added"], [item["reason"] for item in report["failed"]]) == (
        2,
        ["SV chưa có tài khoản."],
    )

    topic = {"title": "Đề tài đầu tiên", "description": "Mô tả.", "department_id": 1}
    topic_id = client_as("giangvien1").post("/api/topics", json=topic).json()["id"]
    review = client_as("giangvien2").post(f"/api/topics/{topic_id}/review", json={"approve": True})
    assert review.json()["status"] == "Đã duyệt"
    first = client_as("moi1")
    assert first.post("/api/registrations", json={"topic_id": topic_id}).status_code == 201
    attach(first, sample_file("bang_diem.pdf"))
    form = first.post(f"{MINE}/submit", json={"signature": ink}).json()
    assert form["status"] == "Chờ GVHD chính"


def run(url, *arguments):
    return subprocess.run(
        [sys.executable, "-m", "app.setup", *arguments],
        cwd=Path(__file__).parents[1],
        env={**os.environ, "DATABASE_URL": url, "SMTP_HOST": "", "SITE_URL": "http://kltn.test"},
        capture_output=True,
        text=True,
        check=False,
    )


def test_command_installs_an_empty_system_once():
    create_database(SETUP_DATABASE)
    address = make_url(settings.database_url).set(database=SETUP_DATABASE)
    url = address.render_as_string(hide_password=False)
    wrong = run(url, "--name", "Lê Minh Quân", "--email", "khong-phai-email")
    assert (wrong.returncode, wrong.stderr.strip()) == (1, "Email không hợp lệ.")

    arguments = ("--name", "Lê Minh Quân", "--email", "quantri@fit.test")
    done = run(url, *arguments)
    assert done.returncode == 0, done.stderr
    assert re.search(r"tại: http://kltn\.test/set-password\?token=\S+$", done.stdout.strip())

    again = run(url, *arguments)
    message = "Cơ sở dữ liệu đã có dữ liệu nên không cài lại."
    assert (again.returncode, again.stderr.strip()) == (1, message)
