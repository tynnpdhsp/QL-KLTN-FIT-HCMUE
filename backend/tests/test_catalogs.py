import pytest

from tests.test_topics import refused
from tests.test_users import STUDY, account


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


def names(client, path):
    return [item["name"] for item in client.get(f"/api/{path}").json()]


def test_catalogs_start_with_the_faculty_lists(admin):
    assert names(admin, "majors") == [
        "Sư phạm Tin học",
        "Công nghệ Thông tin",
        "Công nghệ Giáo dục",
    ]
    assert names(admin, "departments") == [
        "Khoa học Máy tính",
        "Hệ thống Thông tin và Mạng Truyền thông",
        "Phương pháp Giảng dạy Tin học",
        "Công nghệ Giáo dục",
    ]


def test_new_major_can_be_given_to_a_student(admin):
    reply = admin.post("/api/majors", json={"name": " An toàn  thông tin "})
    assert (reply.status_code, reply.json()["name"]) == (201, "An toàn thông tin")
    assert names(admin, "majors")[-1] == "An toàn thông tin"
    study = {**STUDY, "major_id": reply.json()["id"]}
    created = admin.post("/api/users", json=account("SV", student=study)).json()
    assert created["student"]["major"]["name"] == "An toàn thông tin"


def test_new_department_can_be_given_to_a_lecturer(admin, client_as):
    created = admin.post("/api/departments", json={"name": "An ninh mạng"}).json()
    assert names(client_as("gv01"), "departments")[-1] == "An ninh mạng"
    work = {"degree": "Tiến sĩ", "department_id": created["id"]}
    saved = admin.post("/api/users", json=account("GV", "Bộ môn", lecturer=work)).json()
    assert saved["lecturer"]["department"]["name"] == "An ninh mạng"


def test_renamed_items_show_the_new_name(admin, client_as):
    assert admin.put("/api/majors/2", json={"name": "Kỹ thuật phần mềm"}).status_code == 200
    student = client_as("sv01").get("/api/profile").json()["student"]
    assert student["major"]["name"] == "Kỹ thuật phần mềm"
    admin.put("/api/departments/1", json={"name": "Trí tuệ nhân tạo"})
    assert client_as("gv01").get("/api/auth/me").json()["department"]["name"] == "Trí tuệ nhân tạo"


@pytest.mark.parametrize(
    ("path", "label", "taken", "limit"),
    [
        ("majors", "ngành", "công nghệ thông tin", 100),
        ("departments", "bộ môn", "KHOA HỌC  MÁY TÍNH", 150),
    ],
)
def test_names_must_be_filled_and_different(admin, path, label, taken, limit):
    title = label.capitalize()
    for call in (
        lambda name: admin.post(f"/api/{path}", json={"name": name}),
        lambda name: admin.put(f"/api/{path}/3", json={"name": name}),
    ):
        refused(call(" "), 422, f"Hãy nhập tên {label}.")
        refused(call("a" * (limit + 1)), 422, f"Tên {label} dài tối đa {limit} ký tự.")
        refused(call(taken), 409, f"{title} này đã có trong danh mục.")
    own = names(admin, path)[2]
    assert admin.put(f"/api/{path}/3", json={"name": own.upper()}).json()["name"] == own.upper()
    refused(admin.put(f"/api/{path}/99", json={"name": "Mới"}), 404, f"Không tìm thấy {label}.")


@pytest.mark.parametrize("name", ["sv01", "gv01", "bm01", "bcnkhoa", "thukykhoa", "hotro"])
def test_only_the_admin_changes_catalogs(client_as, name):
    client = client_as(name)
    assert client.get("/api/majors").status_code == 403
    for path in ("majors", "departments"):
        assert client.post(f"/api/{path}", json={"name": "Mới"}).status_code == 403
        assert client.put(f"/api/{path}/1", json={"name": "Mới"}).status_code == 403
