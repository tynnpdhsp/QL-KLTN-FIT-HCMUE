import pytest
from sqlalchemy import select

from app.business.form import Form
from app.business.period import Enrollment
from app.data.period import PeriodDB
from app.data.user import UserDB
from sample.load import ENROLLED
from tests.test_registrations import attach, form_of
from tests.test_topics import refused

SENT = "SV đã gửi phiếu đăng ký nên không gỡ được."
ENDED = "Đợt khóa luận đã kết thúc nên không sửa được."


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


def path_of(period):
    return f"/api/periods/{period.id}/students"


@pytest.fixture
def path(session):
    return path_of(PeriodDB(session).current())


def id_of(session, account):
    return UserDB(session).read_by_email(f"{account}@fit.test").id


def add(admin, session, path, account):
    return admin.post(path, json={"student_id": id_of(session, account)})


def remove(admin, session, path, account):
    return admin.delete(f"{path}/{id_of(session, account)}")


def test_list_tells_how_far_each_registration_is(admin, path):
    listed = admin.get(path).json()
    assert len(listed) == len(ENROLLED)
    assert [item["code"] for item in listed] == sorted(item["code"] for item in listed)
    assert listed[0] == {
        "id": listed[0]["id"],
        "name": "Nguyễn Hoàng An",
        "code": "49.01.104.901",
        "email": "sv01@fit.test",
        "major": "Công nghệ Thông tin",
        "class_name": "49.01.CNTTB",
        "registration": None,
        "registered": False,
    }
    states = [(item["registration"], item["registered"]) for item in listed[1:8]]
    assert states == [
        (None, False),
        ("Nháp", False),
        ("Chờ GVHD chính", True),
        ("Chờ Bộ môn", True),
        ("Chờ BCN Khoa", True),
        ("Không đồng ý", True),
        ("Hoàn thành", True),
    ]


def test_students_join_the_period(admin, client_as, session, path):
    assert client_as("sv19").get("/api/topics/open").status_code == 409
    reply = add(admin, session, path, "sv19")
    assert (reply.status_code, reply.json()["name"]) == (201, "Lương Ngọc Bích")
    for account in ("sv20", "cu01"):
        assert add(admin, session, path, account).status_code == 201
    names = [item["name"] for item in admin.get(path).json()]
    assert {"Lương Ngọc Bích", "Châu Minh Khôi", "Nguyễn Thị Kim Chi"} <= set(names)
    assert client_as("sv19").get("/api/topics/open").status_code == 200


def test_nobody_joins_twice(admin, session, path):
    refused(add(admin, session, path, "sv01"), 409, "SV đã có trong đợt.")
    assert len(admin.get(path).json()) == len(ENROLLED)


def test_only_students_can_join(admin, session, path):
    refused(add(admin, session, path, "gv01"), 404, "Không tìm thấy SV.")
    refused(admin.post(path, json={"student_id": 9999}), 404, "Không tìm thấy SV.")


def test_student_who_has_not_registered_can_be_removed(admin, client_as, session, path):
    assert remove(admin, session, path, "sv01").status_code == 204
    assert "49.01.104.901" not in [item["code"] for item in admin.get(path).json()]
    message = "Bạn chưa có trong đợt khóa luận này."
    refused(client_as("sv01").get("/api/topics/open"), 409, message)
    refused(client_as("sv01").post("/api/registrations", json={"topic_id": 1}), 409, message)
    refused(remove(admin, session, path, "sv01"), 404, "SV không có trong đợt khóa luận này.")


def test_unsent_draft_goes_with_the_student(admin, session, path):
    draft = form_of(session, "sv03").id
    assert remove(admin, session, path, "sv03").status_code == 204
    assert session.scalar(select(Form.id).where(Form.id == draft)) is None
    student = id_of(session, "sv03")
    query = select(Enrollment.id).where(Enrollment.student_id == student)
    assert session.scalars(query).all() == []


@pytest.mark.parametrize("account", ["sv04", "sv07", "sv08", "sv17"])
def test_student_who_has_registered_stays(admin, session, path, account):
    refused(remove(admin, session, path, account), 409, SENT)
    assert len(admin.get(path).json()) == len(ENROLLED)


def test_sending_the_form_closes_the_way_out(admin, client_as, session, path, sample_file, ink):
    student = client_as("sv03")
    attach(student, sample_file("bang_diem.pdf"))
    student.post("/api/registrations/mine/submit", json={"signature": ink})
    refused(remove(admin, session, path, "sv03"), 409, SENT)


def test_ended_period_is_read_only(admin, session):
    old = path_of(next(item for item in PeriodDB(session).read_list() if item.ended_on))
    assert len(admin.get(old).json()) == 10
    refused(add(admin, session, old, "sv19"), 409, ENDED)
    refused(remove(admin, session, old, "cu08"), 409, ENDED)


def test_same_student_can_join_a_later_period(admin, session):
    period = admin.post("/api/periods", json={"start_year": 2027}).json()
    path = f"/api/periods/{period['id']}/students"
    assert add(admin, session, path, "sv01").status_code == 201
    assert [item["name"] for item in admin.get(path).json()] == ["Nguyễn Hoàng An"]


def test_removal_waits_for_a_form_being_sent(race, sample_file, ink):
    admin, student = race.sign_in("quantri"), race.sign_in("sv03")
    attach(student, sample_file("bang_diem.pdf"))
    with race.sessions() as session:
        path, own = path_of(PeriodDB(session).current()), id_of(session, "sv03")
    replies = race.collide(
        "SELECT 1 FROM forms FOR UPDATE",
        lambda: student.post("/api/registrations/mine/submit", json={"signature": ink}),
        lambda: admin.delete(f"{path}/{own}"),
    )
    codes = sorted(reply.status_code for reply in replies)
    assert codes in ([200, 409], [204, 404])


@pytest.mark.parametrize("name", ["sv01", "gv01", "bm01", "bcnkhoa", "thukykhoa", "hotro"])
def test_only_the_admin_manages_the_list(client_as, path, name):
    client = client_as(name)
    assert client.get(path).status_code == 403
    assert client.post(path, json={"student_id": 1}).status_code == 403
    assert client.post(f"{path}/import").status_code == 403
    assert client.delete(f"{path}/1").status_code == 403
