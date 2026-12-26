from datetime import timedelta

import pytest
from sqlalchemy import select

from app.business.log import ActivityLog, Email
from app.data.period import PeriodDB
from tests.test_enrollments import SENT, path_of, remove
from tests.test_forms import confirm, outline_waiting, signatures, states, waiting_of
from tests.test_guides import invite
from tests.test_outlines import MINE as OUTLINE
from tests.test_outlines import PLAN
from tests.test_registrations import MINE, form_of, free_topic
from tests.test_topics import refused

ANSWERED = "GVHD chính đã cho ý kiến nên không rút được."
NOT_WAITING = "Biểu mẫu này không còn chờ xác nhận."


def withdraw(client, form_id):
    return client.post(f"/api/forms/{form_id}/withdraw")


def test_withdrawn_registration_is_free_to_change(client_as, session, ink):
    form, student = form_of(session, "sv04"), client_as("sv04")
    assert student.get(MINE).json()["can_withdraw"] is True
    reply = withdraw(student, form.id)
    assert (reply.status_code, reply.json()["status"]) == (200, "Nháp")
    assert (reply.json()["can_withdraw"], states(reply.json())) == (False, ["next"] * 3)
    assert signatures(reply.json()) == [None] * 4
    assert waiting_of(client_as("gv01")) == []
    assert session.scalars(select(Email)).all() == []
    log = session.scalars(select(ActivityLog)).one()
    assert (log.action, log.user.email) == ("Rút biểu mẫu", "sv04@fit.test")
    assert log.content == "Mẫu 1. Phiếu đăng ký đề tài của Phạm Thùy Dương"

    body = {"topic_id": form.topic_id}
    assert client_as("sv01").post("/api/registrations", json=body).status_code == 201
    changed = student.put(MINE, json={"topic_id": free_topic(session, "gv04").id})
    assert changed.status_code == 200
    sent = student.post(f"{MINE}/submit", json={"signature": ink}).json()
    assert (sent["status"], sent["can_withdraw"]) == ("Chờ GVHD chính", True)
    assert [item["id"] for item in waiting_of(client_as("gv04"))] == [form.id]


def test_topic_may_be_taken_while_the_form_is_withdrawn(client_as, session, sample_file, ink):
    form = form_of(session, "sv04")
    withdraw(client_as("sv04"), form.id)
    other = client_as("sv01")
    other.post("/api/registrations", json={"topic_id": form.topic_id})
    other.put(f"{MINE}/transcript", files={"file": sample_file("bang_diem.pdf")})
    assert other.post(f"{MINE}/submit", json={"signature": ink}).status_code == 200
    reply = client_as("sv04").post(f"{MINE}/submit", json={"signature": ink})
    refused(reply, 409, "Đề tài này đã có SV đăng ký.")


def test_withdrawing_twice_keeps_the_latest_signature(client_as, session, ink):
    form_id, student = form_of(session, "sv04").id, client_as("sv04")
    for _ in range(2):
        assert withdraw(student, form_id).status_code == 200
        assert student.post(f"{MINE}/submit", json={"signature": ink}).status_code == 200
    form = confirm(client_as("gv01"), form_id, ink).json()
    assert signatures(form) == [ink, ink, None, None]
    refused(withdraw(student, form_id), 409, ANSWERED)


def test_nothing_is_withdrawn_after_the_first_opinion(client_as, session, ink):
    form_id, student = form_of(session, "sv04").id, client_as("sv04")
    confirm(client_as("gv01"), form_id, ink)
    assert student.get(MINE).json()["can_withdraw"] is False
    refused(withdraw(student, form_id), 409, ANSWERED)


def test_refused_invitation_does_not_reopen_the_withdrawal(client_as, session, ink):
    form_id, student = form_of(session, "sv04").id, client_as("sv04")
    invite(client_as("gv01"), session, form_id, ink, "gv07")
    confirm(client_as("gv07"), form_id, ink, agree=False, comment="Tôi bận.")
    form = student.get(MINE).json()
    assert (form["status"], form["can_withdraw"]) == ("Chờ GVHD chính", False)
    refused(withdraw(student, form_id), 409, ANSWERED)


def test_nothing_is_withdrawn_after_the_deadline(client_as, session, at):
    due_at = PeriodDB(session).current().deadlines[0].due_at
    form_id, student = form_of(session, "sv04").id, client_as("sv04")
    at((due_at + timedelta(seconds=1)).isoformat())
    assert student.get(MINE).json()["can_withdraw"] is False
    message = "Đã qua hạn đăng ký đề tài nên không rút được."
    refused(withdraw(student, form_id), 409, message)
    at(due_at.isoformat())
    assert withdraw(student, form_id).status_code == 200


@pytest.mark.parametrize("account", ["sv03", "sv07", "sv08"])
def test_only_waiting_forms_are_withdrawn(client_as, session, account):
    assert client_as(account).get(MINE).json()["can_withdraw"] is False
    refused(withdraw(client_as(account), form_of(session, account).id), 409, NOT_WAITING)


@pytest.mark.parametrize("account", ["gv01", "bm01", "quantri", "sv05"])
def test_only_the_author_withdraws(client_as, session, account):
    form_id = form_of(session, "sv04").id
    assert withdraw(client_as(account), form_id).status_code == 403
    assert client_as("sv04").get(MINE).json()["status"] == "Chờ GVHD chính"
    if account != "sv05":
        assert client_as(account).get(f"/api/forms/{form_id}").json()["can_withdraw"] is False


def test_link_in_the_email_tells_the_form_was_withdrawn(client_as, session):
    path = f"/api/forms/{form_of(session, 'sv04').id}"
    withdraw(client_as("sv04"), form_of(session, "sv04").id)
    for account in ("gv01", "bm01"):
        refused(client_as(account).get(path), 403, "SV đã rút biểu mẫu này về để sửa.")
    draft = f"/api/forms/{form_of(session, 'sv03').id}"
    for account, address in (("gv02", path), ("gv01", draft)):
        message = "Bạn không có quyền thực hiện thao tác này."
        refused(client_as(account).get(address), 403, message)


def test_withdrawn_outline_is_edited_and_sent_again(client_as, session, ink, at):
    form_id, student = outline_waiting(client_as("gv02"))["id"], client_as("sv09")
    assert withdraw(student, form_id).json()["status"] == "Nháp"
    assert student.put(OUTLINE, json=PLAN).status_code == 200
    sent = student.post(f"{OUTLINE}/submit", json={"signature": ink}).json()
    assert (sent["status"], sent["can_withdraw"]) == ("Chờ GVHD chính", True)
    due_at = PeriodDB(session).current().deadlines[1].due_at
    at((due_at + timedelta(seconds=1)).isoformat())
    message = "Đã qua hạn nộp đề cương nên không rút được."
    refused(withdraw(student, form_id), 409, message)


def test_minutes_are_not_withdrawn(client_as):
    [item] = waiting_of(client_as("bm02"))
    secretary = client_as("gv03")
    assert secretary.get(f"/api/forms/{item['id']}").json()["can_withdraw"] is False
    refused(withdraw(secretary, item["id"]), 409, "Biên bản đã gửi thì không rút về được.")


def test_student_stays_in_the_period_after_withdrawing(client_as, session):
    withdraw(client_as("sv04"), form_of(session, "sv04").id)
    path = path_of(PeriodDB(session).current())
    refused(remove(client_as("quantri"), session, path, "sv04"), 409, SENT)


def test_withdrawing_while_the_supervisor_answers(race, ink):
    with race.sessions.begin() as session:
        form_id = form_of(session, "sv04").id
    student, lecturer = race.sign_in("sv04"), race.sign_in("gv01")
    replies = race.collide(
        f"SELECT 1 FROM forms WHERE id = {form_id} FOR UPDATE",
        lambda: withdraw(student, form_id),
        lambda: confirm(lecturer, form_id, ink),
    )
    assert sorted(reply.status_code for reply in replies) == [200, 409]
    loser = next(reply for reply in replies if reply.status_code == 409)
    assert loser.json()["detail"] in (ANSWERED, "Biểu mẫu này không còn chờ bạn xác nhận.")
