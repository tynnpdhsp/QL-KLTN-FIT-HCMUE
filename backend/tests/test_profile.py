import pytest
from sqlalchemy import select

from app.business.ballot import BallotMinutes
from app.business.outline import OutlineMinutes
from app.config import settings
from app.data.user import UserDB
from tests.test_auth import login
from tests.test_forms import confirm
from tests.test_registrations import MINE, form_of
from tests.test_topics import refused
from tests.test_users import logs, save

PATH = "/api/profile"
STUDENT = {
    "email": "sv04@fit.test",
    "phone": "0912 345 678",
    "address": "12 Nguyễn Huệ, Thành phố Hồ Chí Minh",
    "birthday": "2005-03-09",
    "birthplace": "Cần Thơ",
}
LECTURER = {
    "email": "gv01@fit.test",
    "phone": "028 3835 2020",
    "address": "222 Lê Văn Sỹ",
    "title": "Giáo sư",
    "degree": "Tiến sĩ",
    "workplace": "Viện Nghiên cứu Mẫu",
}


def test_student_updates_what_the_forms_print(client_as, session):
    student = client_as("sv04")
    assert student.get(PATH).json()["birthplace"] == "Thành phố Hồ Chí Minh"
    saved = student.put(PATH, json=STUDENT)
    assert saved.status_code == 200
    assert {name: saved.json()[name] for name in STUDENT} == STUDENT
    assert student.get(PATH).json() == saved.json()
    form = client_as("gv01").get(f"/api/forms/{form_of(session, 'sv04').id}").json()
    assert (form["student"]["address"], form["student"]["birthday"]) == (
        STUDENT["address"],
        "2005-03-09",
    )
    assert logs(session) == []


def test_student_cannot_change_what_the_faculty_keeps(client_as):
    student = client_as("sv04")
    before = student.get(PATH).json()
    extra = {"name": "Tên khác", "code": "0", "roles": ["Quản trị"], "degree": "Tiến sĩ"}
    after = student.put(PATH, json={**STUDENT, **extra}).json()
    for name in ("name", "roles", "student", "lecturer"):
        assert after[name] == before[name]


def test_lecturer_changes_are_logged_and_used(client_as, session):
    lecturer = client_as("gv01")
    saved = lecturer.put(PATH, json=LECTURER).json()
    assert (saved["phone"], saved["address"]) == ("028 3835 2020", "222 Lê Văn Sỹ")
    assert saved["lecturer"] == {
        "title": "Giáo sư",
        "degree": "Tiến sĩ",
        "workplace": "Viện Nghiên cứu Mẫu",
        "department": {"id": 1, "name": "Khoa học Máy tính"},
    }
    content = "Trần Quốc Bảo, gv01@fit.test: từ Phó giáo sư thành Giáo sư"
    assert logs(session) == [("Đổi học hàm", content, "gv01@fit.test")]
    guide = client_as("sv04").get(MINE).json()["supervisors"][0]
    assert (guide["workplace"], guide["phone"]) == ("Viện Nghiên cứu Mẫu", "028 3835 2020")


def test_new_email_is_used_to_sign_in(client, client_as):
    client_as("sv04").put(PATH, json={**STUDENT, "email": "Duong.Moi@fit.test"})
    assert login(client, "duong.moi").status_code == 200
    assert login(client, "sv04").status_code == 401


def test_empty_details_are_cleared(client_as):
    saved = client_as("sv04").put(PATH, json={"email": "sv04@fit.test", "phone": " "}).json()
    assert [saved[name] for name in ("phone", "address", "birthday", "birthplace")] == [None] * 4


@pytest.mark.parametrize(
    ("account", "change", "status", "message"),
    [
        ("sv04", {"email": ""}, 422, "Hãy nhập email."),
        ("sv04", {"email": "sv04"}, 422, "Email không hợp lệ."),
        ("sv04", {"email": "GV01@fit.test"}, 409, "Email này đã có tài khoản."),
        ("sv04", {"phone": "không có"}, 422, "Số điện thoại không hợp lệ."),
        ("sv04", {"phone": "0" * 21}, 422, "Điện thoại dài tối đa 20 ký tự."),
        ("sv04", {"address": "a" * 256}, 422, "Địa chỉ liên lạc dài tối đa 255 ký tự."),
        ("sv04", {"birthday": "2999-01-01"}, 422, "Ngày sinh không hợp lệ."),
        ("sv04", {"birthday": "1899-12-31"}, 422, "Ngày sinh không hợp lệ."),
        ("sv04", {"birthplace": "a" * 101}, 422, "Nơi sinh dài tối đa 100 ký tự."),
        ("gv01", {"title": "Thạc sĩ"}, 422, "Học hàm phải là Phó giáo sư hoặc Giáo sư."),
        ("gv01", {"degree": "Khác"}, 422, "Học vị phải là Thạc sĩ hoặc Tiến sĩ."),
        ("gv01", {"workplace": "a" * 256}, 422, "Đơn vị công tác dài tối đa 255 ký tự."),
    ],
)
def test_wrong_details_are_refused(client_as, account, change, status, message):
    client = client_as(account)
    before = client.get(PATH).json()
    body = {**(STUDENT if account == "sv04" else LECTURER), **change}
    refused(client.put(PATH, json=body), status, message)
    assert client.get(PATH).json() == before


def test_staff_have_no_profile_page(client, client_as):
    for account in ("quantri", "bcnkhoa", "thukykhoa", "hotro"):
        assert client_as(account).get(PATH).status_code == 403
        assert client_as(account).put(PATH, json=STUDENT).status_code == 403
    assert client.get(PATH).status_code == 401


def test_finished_form_keeps_the_old_details(client_as, session):
    student, admin = client_as("sv08"), client_as("quantri")
    before = student.get(MINE).json()
    assert before["status"] == "Hoàn thành"
    student.put(PATH, json={**STUDENT, "email": "sv08@fit.test"})
    client_as("gv01").put(PATH, json=LECTURER)
    save(admin, "bm01@fit.test", name="Tên Đã Đổi")
    admin.put("/api/majors/1", json={"name": "Ngành đã đổi"})
    admin.put("/api/departments/1", json={"name": "Bộ môn đã đổi"})
    assert student.get(MINE).json() == before


def test_form_keeps_the_details_of_the_day_it_is_finished(client_as, session, ink):
    form_id = form_of(session, "sv06").id
    student, path = client_as("sv06"), f"/api/forms/{form_of(session, 'sv06').id}"
    first = {**STUDENT, "email": "sv06@fit.test", "address": "Địa chỉ lúc hoàn thành"}
    student.put(PATH, json=first)
    assert confirm(client_as("bcnkhoa"), form_id, ink).json()["status"] == "Hoàn thành"
    student.put(PATH, json={**first, "address": "Địa chỉ mới"})
    assert student.get(path).json()["student"]["address"] == "Địa chỉ lúc hoàn thành"
    assert student.get("/api/profile").json()["address"] == "Địa chỉ mới"


@pytest.mark.parametrize(
    ("kind", "account", "viewer", "renamed"),
    [(OutlineMinutes, "sv12", "gv05", "gv04"), (BallotMinutes, "sv17", "gv03", "gv04")],
)
def test_finished_minutes_keep_the_names_of_the_council(
    client_as, session, kind, account, viewer, renamed
):
    owner = UserDB(session).read_by_email(f"{account}@fit.test")
    minutes = session.scalars(select(kind)).all()
    form_id = next(item.id for item in minutes if item.enrollment.student_id == owner.id)
    path, admin = f"/api/forms/{form_id}", client_as("quantri")
    before = client_as(viewer).get(path).json()
    assert (before["status"], "Đặng Ngọc Lan" in str(before["content"])) == ("Hoàn thành", True)
    for person in (renamed, "bm01"):
        save(admin, f"{person}@fit.test", name="Tên Đã Đổi")
    assert client_as(viewer).get(path).json() == before


def test_form_without_kept_details_still_opens(client_as, session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "storage_dir", tmp_path)
    form = client_as("sv08").get(MINE).json()
    student = UserDB(session).read_by_email("sv08@fit.test")
    assert form["student"]["name"] == student.name
