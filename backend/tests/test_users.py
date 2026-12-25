import pytest
from sqlalchemy import select

from app.business.log import ActivityLog, Email
from app.business.user import Lecturer, Student
from app.data.user import UserDB
from tests.test_auth import login
from tests.test_passwords import DEAD, NEW, sent, set_by_link, token_in
from tests.test_topics import refused

STUDY = {
    "code": "50.01.104.001",
    "major_id": 2,
    "course": "50",
    "class_name": "50.01.CNTTA",
    "program": "Chính quy",
}
WORK = {"title": None, "degree": "Thạc sĩ", "workplace": "Trường Đại học Mẫu", "department_id": 1}
TAKEN = "Email này đã có tài khoản."
BOTH = "Một tài khoản không giữ cả vai trò SV và GV."
HEAD = "Vai trò Bộ môn chỉ gán được cho GV đã có bộ môn."


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


def account(*roles, **more):
    body = {"name": "Trần Văn Mới", "email": "moi@fit.test", "roles": roles}
    return {**body, "student": STUDY, "lecturer": WORK, **more}


def find(admin, email):
    return next(item for item in admin.get("/api/users").json() if item["email"] == email)


def save(admin, who, **changes):
    found = find(admin, who)
    study, work = found["student"], found["lecturer"]
    body = {
        "name": found["name"],
        "email": who,
        "roles": found["roles"],
        "student": {**study, "major_id": study["major"]["id"]} if study else STUDY,
        "lecturer": {**work, "department_id": (work["department"] or {}).get("id")}
        if work
        else WORK,
    }
    return admin.put(f"/api/users/{found['id']}", json={**body, **changes})


def lock(admin, email, locked=True):
    return admin.put(f"/api/users/{find(admin, email)['id']}/lock", json={"locked": locked})


def logs(session):
    entries = session.scalars(select(ActivityLog).order_by(ActivityLog.id))
    return [(entry.action, entry.content, entry.user.email) for entry in entries]


def test_list_shows_what_each_account_is(admin):
    listed = admin.get("/api/users").json()
    assert len(listed) == 4 + 11 + 22 + 10
    names = [item["name"] for item in listed]
    order = ("Nguyễn Thị Mai Anh", "Trần Quốc Bảo", "Lê Quốc Dũng", "Đỗ Quang Vinh")
    assert [name for name in names if name in order] == list(order)
    student = find(admin, "sv01@fit.test")
    assert (student["roles"], student["lecturer"]) == (["SV"], None)
    assert student["student"] == {
        "code": "49.01.104.901",
        "major": {"id": 2, "name": "Công nghệ Thông tin"},
        "course": "49",
        "class_name": "49.01.CNTTB",
        "program": "Chính quy",
    }
    head = find(admin, "bm01@fit.test")
    assert (head["roles"], head["student"]) == (["GV", "Bộ môn"], None)
    assert head["lecturer"]["department"]["name"] == "Khoa học Máy tính"
    assert find(admin, "gv07@fit.test")["lecturer"]["department"] is None
    staff = find(admin, "quantri@fit.test")
    assert (staff["student"], staff["lecturer"]) == (None, None)
    assert [find(admin, f"{name}@fit.test")["activated"] for name in ("sv19", "sv20")] == [
        True,
        False,
    ]


def test_new_student_gets_an_email_and_signs_in(admin, client, session):
    reply = admin.post(
        "/api/users", json=account("SV", name="  Trần   Văn Mới ", email="Moi@FIT.test")
    )
    assert reply.status_code == 201
    created = reply.json()
    assert (created["name"], created["email"]) == ("Trần Văn Mới", "moi@fit.test")
    assert (created["roles"], created["activated"], created["locked"]) == (["SV"], False, False)
    assert created["student"] == {
        "code": "50.01.104.001",
        "major": {"id": 2, "name": "Công nghệ Thông tin"},
        "course": "50",
        "class_name": "50.01.CNTTA",
        "program": "Chính quy",
    }
    assert isinstance(UserDB(session).read(created["id"]), Student)

    [email] = sent(session)
    assert email.recipient_id == created["id"]
    assert email.subject == "Đặt mật khẩu cho tài khoản mới"
    assert "Bạn đăng nhập bằng email moi@fit.test." in email.body
    assert login(client, "moi", "").status_code == 401
    assert set_by_link(client, token_in(email)).status_code == 204
    assert login(client, "moi", NEW).json()["roles"] == ["SV"]
    assert find(admin, "moi@fit.test")["activated"] is True
    assert logs(session) == []


def test_lecturer_from_outside_has_no_department(admin, client, session):
    work = {**WORK, "department_id": None}
    created = admin.post("/api/users", json=account("GV", lecturer=work)).json()
    assert created["lecturer"] == {
        "title": None,
        "degree": "Thạc sĩ",
        "workplace": "Trường Đại học Mẫu",
        "department": None,
    }
    set_by_link(client, token_in(sent(session)[0]))
    assert login(client, "moi", NEW).json()["department"] is None


@pytest.mark.parametrize(
    "roles", [["BCN Khoa"], ["Thư ký khoa", "Hỗ trợ kỹ thuật"], ["Quản trị", "GV", "Bộ môn"]]
)
def test_account_can_hold_several_roles(admin, roles):
    created = admin.post("/api/users", json=account(*roles))
    assert (created.status_code, created.json()["roles"]) == (201, roles)


@pytest.mark.parametrize(
    ("change", "status", "message"),
    [
        ({"name": " "}, 422, "Hãy nhập họ và tên."),
        ({"name": "a" * 101}, 422, "Họ và tên dài tối đa 100 ký tự."),
        ({"email": ""}, 422, "Hãy nhập email."),
        ({"email": "khong-phai-email"}, 422, "Email không hợp lệ."),
        ({"email": "a@b"}, 422, "Email không hợp lệ."),
        ({"email": "a,b@fit.test"}, 422, "Email không hợp lệ."),
        ({"email": "SV01@fit.test"}, 409, TAKEN),
        ({"roles": []}, 422, "Hãy chọn ít nhất một vai trò."),
        ({"roles": ["SV", "GV"]}, 422, BOTH),
        ({"roles": ["SV", "Bộ môn"]}, 422, HEAD),
        ({"roles": ["Bộ môn"]}, 422, HEAD),
        ({"roles": ["GV", "Bộ môn"], "lecturer": {**WORK, "department_id": None}}, 422, HEAD),
        ({"student": {**STUDY, "code": ""}}, 422, "Hãy nhập mã số SV."),
        ({"student": {**STUDY, "code": "49.01.104.901"}}, 409, "Mã số SV này đã có tài khoản."),
        ({"student": {**STUDY, "major_id": None}}, 422, "Hãy chọn ngành."),
        ({"student": {**STUDY, "major_id": 99}}, 404, "Không tìm thấy ngành."),
        ({"student": {**STUDY, "course": ""}}, 422, "Hãy nhập khóa."),
        ({"student": {**STUDY, "class_name": ""}}, 422, "Hãy nhập lớp."),
        ({"student": {**STUDY, "program": ""}}, 422, "Hãy nhập hệ đào tạo."),
        (
            {"roles": ["GV"], "lecturer": {**WORK, "degree": "Cử nhân"}},
            422,
            "Học vị phải là Thạc sĩ hoặc Tiến sĩ.",
        ),
        (
            {"roles": ["GV"], "lecturer": {**WORK, "title": "Tiến sĩ"}},
            422,
            "Học hàm phải là Phó giáo sư hoặc Giáo sư.",
        ),
        (
            {"roles": ["GV"], "lecturer": {**WORK, "department_id": 99}},
            404,
            "Không tìm thấy bộ môn.",
        ),
    ],
)
def test_wrong_accounts_are_refused(admin, session, change, status, message):
    refused(admin.post("/api/users", json={**account("SV"), **change}), status, message)
    assert sent(session) == []
    assert "moi@fit.test" not in [item["email"] for item in admin.get("/api/users").json()]


def test_two_admins_adding_the_same_person(admin, monkeypatch):
    monkeypatch.setattr(UserDB, "has_email", lambda self, email, own: False)
    reply = admin.post("/api/users", json=account("SV", email="sv01@fit.test"))
    refused(reply, 409, "Email hoặc mã số SV này đã có tài khoản.")


def test_later_emails_go_to_the_new_address(admin, client, session):
    student = {**STUDY, "code": "49.01.104.901", "class_name": "49.01.CNTTC"}
    saved = save(admin, "sv01@fit.test", email="an.moi@fit.test", student=student).json()
    assert (saved["email"], saved["student"]["class_name"]) == ("an.moi@fit.test", "49.01.CNTTC")
    client.post("/api/auth/forgot", json={"email": "an.moi@fit.test"})
    assert session.scalars(select(Email)).one().recipient.email == "an.moi@fit.test"
    assert login(client, "sv01").status_code == 401
    assert login(client, "an.moi").status_code == 200


def test_wrong_address_is_corrected_before_the_first_sign_in(admin, client, session):
    admin.post("/api/users", json=account("SV", email="nham@fit.test"))
    save(admin, "nham@fit.test", name="Trần Văn Mới", email="dung@fit.test")
    first, second = sent(session)
    assert first.subject == second.subject == "Đặt mật khẩu cho tài khoản mới"
    assert "Bạn đăng nhập bằng email dung@fit.test." in second.body
    refused(set_by_link(client, token_in(first)), 409, DEAD)
    assert set_by_link(client, token_in(second)).status_code == 204
    assert login(client, "dung", NEW).status_code == 200


def test_new_address_closes_the_links_sent_before(admin, client, session):
    client.post("/api/auth/forgot", json={"email": "sv01@fit.test"})
    save(admin, "sv01@fit.test", email="an.moi@fit.test")
    [email] = sent(session)
    refused(set_by_link(client, token_in(email)), 409, DEAD)


def test_edit_keeps_emails_and_codes_apart(admin):
    refused(save(admin, "sv01@fit.test", email="sv02@fit.test"), 409, TAKEN)
    taken = {**STUDY, "code": "49.01.104.902"}
    refused(save(admin, "sv01@fit.test", student=taken), 409, "Mã số SV này đã có tài khoản.")
    assert save(admin, "sv01@fit.test").status_code == 200
    assert find(admin, "sv01@fit.test")["student"]["code"] == "49.01.104.901"


def test_roles_open_and_close_functions(admin, client_as, session):
    lecturer = client_as("gv05")
    assert lecturer.get("/api/topics/reviews").status_code == 403
    assert save(admin, "gv05@fit.test", roles=["GV", "Bộ môn"]).json()["roles"] == ["GV", "Bộ môn"]
    assert lecturer.get("/api/topics/reviews").status_code == 200
    assert lecturer.get("/api/topics/mine").status_code == 200
    save(admin, "gv05@fit.test", roles=["GV"])
    assert lecturer.get("/api/topics/reviews").status_code == 403
    assert lecturer.get("/api/topics/mine").status_code == 200
    assert logs(session) == [
        (
            "Đổi vai trò",
            "Bùi Đức Trí, gv05@fit.test: từ GV thành GV, Bộ môn",
            "quantri@fit.test",
        ),
        (
            "Đổi vai trò",
            "Bùi Đức Trí, gv05@fit.test: từ GV, Bộ môn thành GV",
            "quantri@fit.test",
        ),
    ]


def test_staff_account_becomes_a_lecturer(admin, client_as, session):
    saved = save(admin, "bcnkhoa@fit.test", roles=["GV", "BCN Khoa"])
    assert saved.status_code == 200
    assert (saved.json()["roles"], saved.json()["lecturer"]["degree"]) == (
        ["GV", "BCN Khoa"],
        "Thạc sĩ",
    )
    dean = UserDB(session).read_by_email("bcnkhoa@fit.test")
    assert isinstance(dean, Lecturer) and dean.department.name == "Khoa học Máy tính"
    client = client_as("bcnkhoa")
    assert client.get("/api/topics/mine").json() == []
    assert client.get("/api/forms/waiting").status_code == 200
    [entry] = logs(session)
    assert entry[1].endswith("từ BCN Khoa thành GV, BCN Khoa")


def test_admin_becomes_a_lecturer_too(admin, session):
    saved = save(admin, "quantri@fit.test", roles=["Quản trị", "GV"])
    assert (saved.status_code, saved.json()["roles"]) == (200, ["Quản trị", "GV"])
    me = admin.get("/api/auth/me").json()
    assert (me["roles"], me["department"]["name"]) == (["Quản trị", "GV"], "Khoa học Máy tính")
    assert admin.get("/api/users").status_code == 200
    assert logs(session)[0][2] == "quantri@fit.test"


def test_staff_account_becomes_a_student(admin):
    saved = save(admin, "hotro@fit.test", roles=["SV", "Hỗ trợ kỹ thuật"]).json()
    assert (saved["roles"], saved["student"]["code"]) == (["SV", "Hỗ trợ kỹ thuật"], STUDY["code"])
    taken = {**STUDY, "code": "49.01.104.901"}
    reply = save(admin, "thukykhoa@fit.test", roles=["SV"], student=taken)
    refused(reply, 409, "Mã số SV này đã có tài khoản.")
    assert find(admin, "thukykhoa@fit.test")["roles"] == ["Thư ký khoa"]


def test_students_and_lecturers_do_not_swap(admin):
    reply = save(admin, "sv01@fit.test", roles=["GV"])
    refused(reply, 422, "Tài khoản của SV không gán được vai trò GV.")
    reply = save(admin, "gv01@fit.test", roles=["SV"])
    refused(reply, 422, "Tài khoản của GV không gán được vai trò SV.")
    assert find(admin, "sv01@fit.test")["roles"] == ["SV"]


def test_new_degree_and_title_are_logged(admin, session):
    work = {**WORK, "degree": "Tiến sĩ", "title": "Phó giáo sư"}
    save(admin, "gv05@fit.test", lecturer=work)
    assert [entry[:2] for entry in logs(session)] == [
        ("Đổi học hàm", "Bùi Đức Trí, gv05@fit.test: từ không có thành Phó giáo sư"),
        ("Đổi học vị", "Bùi Đức Trí, gv05@fit.test: từ Thạc sĩ thành Tiến sĩ"),
    ]


def test_locked_account_cannot_sign_in_until_unlocked(admin, client, client_as, session):
    student = client_as("sv01")
    assert lock(admin, "sv01@fit.test").json()["locked"] is True
    refused(login(client, "sv01"), 403, "Tài khoản của bạn đã bị khóa.")
    assert student.get("/api/auth/me").status_code == 401
    assert lock(admin, "sv01@fit.test", False).json()["locked"] is False
    assert login(client, "sv01").status_code == 200
    assert [entry[:2] for entry in logs(session)] == [
        (
            "Đổi trạng thái tài khoản",
            "Nguyễn Hoàng An, sv01@fit.test: từ Hoạt động thành Đã khóa",
        ),
        (
            "Đổi trạng thái tài khoản",
            "Nguyễn Hoàng An, sv01@fit.test: từ Đã khóa thành Hoạt động",
        ),
    ]


def test_locking_twice_is_logged_once(admin, session):
    lock(admin, "sv01@fit.test")
    lock(admin, "sv01@fit.test")
    assert len(logs(session)) == 1


def test_admin_keeps_the_way_in(admin):
    refused(lock(admin, "quantri@fit.test"), 409, "Bạn không khóa được tài khoản của mình.")
    reply = save(admin, "quantri@fit.test", roles=["Thư ký khoa"])
    refused(reply, 409, "Bạn không gỡ được vai trò Quản trị của mình.")
    assert find(admin, "quantri@fit.test")["roles"] == ["Quản trị"]


def test_unknown_account(admin):
    refused(admin.put("/api/users/9999", json=account("SV")), 404, "Không tìm thấy tài khoản.")
    reply = admin.put("/api/users/9999/lock", json={"locked": True})
    refused(reply, 404, "Không tìm thấy tài khoản.")


@pytest.mark.parametrize("name", ["sv01", "gv01", "bm01", "bcnkhoa", "thukykhoa", "hotro"])
def test_only_the_admin_manages_accounts(client_as, name):
    client = client_as(name)
    assert client.get("/api/users").status_code == 403
    assert client.post("/api/users", json=account("Quản trị")).status_code == 403
    assert client.put("/api/users/1", json=account("Quản trị")).status_code == 403
    assert client.put("/api/users/1/lock", json={"locked": True}).status_code == 403
    assert client.get("/api/users/template?kind=student").status_code == 403
    assert client.post("/api/users/import?kind=student").status_code == 403
