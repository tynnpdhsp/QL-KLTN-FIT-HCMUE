import pytest
from sqlalchemy import select

from app.business.form import Approval, Form
from app.business.status import RoleName
from app.business.user import Role
from app.data.period import PeriodDB
from tests.test_forms import confirm, waiting_of
from tests.test_guides import invite, user_of
from tests.test_registrations import MINE, attach, form_of, free_topic
from tests.test_topics import draft
from tests.test_withdrawals import withdraw

ANSWERED = "/api/forms/answered"


def answered_by(client):
    return client.get(ANSWERED).json()


def find(client, form_id):
    return next((item for item in answered_by(client) if item["id"] == form_id), None)


def send_again(client, ink):
    return client.post(f"{MINE}/submit", json={"signature": ink})


def grant(session, account, role):
    [found], user = (
        session.scalars(select(Role).where(Role.name == role)),
        user_of(session, account),
    )
    user.roles.append(found)
    session.flush()


def test_confirmed_form_moves_to_the_answered_list(client_as, session, ink):
    form, lecturer = form_of(session, "sv04"), client_as("gv01")
    assert find(lecturer, form.id) is None
    confirm(lecturer, form.id, ink, comment="Đồng ý hướng dẫn.")
    assert form.id not in [item["id"] for item in waiting_of(lecturer)]
    given = session.scalars(select(Approval).where(Approval.form_id == form.id)).one()
    assert answered_by(lecturer)[0] == {
        "id": form.id,
        "name": "Phiếu đăng ký đề tài",
        "student": "Phạm Thùy Dương",
        "code": "49.01.104.904",
        "topic": form.topic.title,
        "result": "Đồng ý",
        "person_id": user_of(session, "gv01").id,
        "person": "Trần Quốc Bảo",
        "answered_at": given.at.isoformat(),
        "status": "Chờ Bộ môn",
    }


def test_list_follows_the_form_to_the_last_level(client_as, session, ink):
    form_id, lecturer = form_of(session, "sv05").id, client_as("gv01")
    assert find(lecturer, form_id)["status"] == "Chờ Bộ môn"
    confirm(client_as("bm01"), form_id, ink)
    assert find(lecturer, form_id)["status"] == "Chờ BCN Khoa"
    confirm(client_as("bcnkhoa"), form_id, ink)
    for account in ("gv01", "bm01", "bcnkhoa"):
        row = find(client_as(account), form_id)
        assert (row["result"], row["status"]) == ("Đồng ý", "Hoàn thành")


def test_returned_form_is_listed_until_it_waits_again(client_as, session, ink):
    form_id, lecturer, head = form_of(session, "sv05").id, client_as("gv01"), client_as("bm01")
    confirm(head, form_id, ink, agree=False, comment="Đề tài còn rộng.")
    assert (find(lecturer, form_id)["result"], find(lecturer, form_id)["status"]) == (
        "Đồng ý",
        "Không đồng ý",
    )
    assert find(head, form_id)["result"] == "Không đồng ý"

    send_again(client_as("sv05"), ink)
    assert form_id in [item["id"] for item in waiting_of(lecturer)]
    assert find(lecturer, form_id) is None
    assert find(head, form_id)["status"] == "Chờ GVHD chính"

    confirm(lecturer, form_id, ink)
    confirm(head, form_id, ink)
    assert find(head, form_id)["result"] == "Đồng ý"


def test_withdrawn_form_is_not_listed(client_as, session, ink):
    form_id, lecturer = form_of(session, "sv04").id, client_as("gv01")
    confirm(lecturer, form_id, ink, agree=False, comment="Cần bổ sung bảng điểm.")
    assert find(lecturer, form_id)["status"] == "Không đồng ý"
    send_again(client_as("sv04"), ink)
    withdraw(client_as("sv04"), form_id)
    assert find(lecturer, form_id) is None


def test_latest_answer_comes_first(client_as, session, ink):
    dean, form_id = client_as("bcnkhoa"), form_of(session, "sv06").id
    confirm(dean, form_id, ink)
    rows = answered_by(dean)
    assert rows[0]["id"] == form_id and len(rows) > 20
    times = [item["answered_at"] for item in rows]
    assert times == sorted(times, reverse=True)
    assert len({item["id"] for item in rows}) == len(rows)


def test_colleagues_in_the_same_role_see_who_confirmed(client_as, session, ink):
    grant(session, "gv05", RoleName.DEPARTMENT)
    grant(session, "gv06", RoleName.DEPARTMENT)
    grant(session, "thukykhoa", RoleName.DEAN)
    form_id = form_of(session, "sv05").id
    confirm(client_as("bm01"), form_id, ink)
    assert find(client_as("gv05"), form_id)["person"] == "Lý Gia Khánh"
    assert find(client_as("gv06"), form_id) is None
    assert find(client_as("thukykhoa"), form_id) is None

    confirm(client_as("bcnkhoa"), form_id, ink)
    row = find(client_as("thukykhoa"), form_id)
    assert (row["person"], row["status"]) == ("Phạm Thị Thu Hà", "Hoàn thành")
    assert find(client_as("gv05"), form_id)["person"] == "Lý Gia Khánh"


def test_person_at_two_levels_is_asked_twice_and_listed_once(client_as, session, sample_file, ink):
    student, head = client_as("sv01"), client_as("bm01")
    topic_id = head.post("/api/topics", json=draft(head)).json()["id"]
    head.post(f"/api/topics/{topic_id}/review", json={"approve": True})
    form_id = student.post("/api/registrations", json={"topic_id": topic_id}).json()["id"]
    attach(student, sample_file("bang_diem.pdf"))
    send_again(student, ink)
    confirm(head, form_id, ink, comment="Đồng ý hướng dẫn.")
    assert form_id in [item["id"] for item in waiting_of(head)]
    assert find(head, form_id) is None
    confirm(head, form_id, ink, agree=False, comment="Bộ môn cần xem lại.")
    [row] = [item for item in answered_by(head) if item["id"] == form_id]
    assert (row["result"], row["status"]) == ("Không đồng ý", "Không đồng ý")


def test_lecturer_who_declined_no_longer_sees_the_form(client_as, session, ink):
    form_id = form_of(session, "sv04").id
    invite(client_as("gv01"), session, form_id, ink, "gv07")
    assert find(client_as("gv01"), form_id)["status"] == "Chờ GVHD phụ"
    confirm(client_as("gv07"), form_id, ink, agree=False, comment="Tôi bận.")
    assert find(client_as("gv07"), form_id) is None
    assert client_as("gv07").get(f"/api/forms/{form_id}").status_code == 403


def test_earlier_supervisor_loses_the_form_with_the_topic(client_as, session, ink):
    form_id, student = form_of(session, "sv04").id, client_as("sv04")
    confirm(client_as("gv01"), form_id, ink, agree=False, comment="Hãy chọn đề tài khác.")
    assert find(client_as("gv01"), form_id) is not None
    assert student.put(MINE, json={"topic_id": free_topic(session).id}).status_code == 200
    assert find(client_as("gv01"), form_id) is None
    assert client_as("gv01").get(f"/api/forms/{form_id}").status_code == 403


def test_chair_finds_the_minutes_again(client_as, session, ink):
    chair = client_as("bm02")
    [waits] = waiting_of(chair)
    confirm(chair, waits["id"], ink)
    row = find(chair, waits["id"])
    assert (row["name"], row["result"], row["status"]) == (
        "Biên bản thông qua đề cương",
        "Đồng ý",
        "Hoàn thành",
    )


@pytest.mark.parametrize(
    "account", ["gv01", "gv02", "gv03", "gv05", "bm01", "bm02", "bm03", "bm04", "bcnkhoa"]
)
def test_every_listed_form_opens_and_belongs_to_the_period(client_as, session, account):
    client, period = client_as(account), PeriodDB(session).current()
    rows = answered_by(client)
    assert rows
    for row in rows:
        reply = client.get(f"/api/forms/{row['id']}")
        assert (reply.status_code, reply.json()["status"]) == (200, row["status"])
        assert session.get(Form, row["id"]).enrollment.period_id == period.id


def test_only_approvers_have_answered_forms(client_as):
    for account in ("sv01", "quantri", "thukykhoa"):
        assert client_as(account).get(ANSWERED).status_code == 403
