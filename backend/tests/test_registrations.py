from datetime import timedelta

import pytest
from sqlalchemy import select

from app.business.log import ActivityLog, Email
from app.business.status import DeadlineName, TopicStatus
from app.business.topic import Topic
from app.data.period import DeadlineDB, EnrollmentDB, PeriodDB
from app.data.user import UserDB
from tests.test_topics import refused

MINE = "/api/registrations/mine"
TAKEN = "Bạn đã có phiếu đăng ký trong đợt này."
SENT = "Mẫu này đã được gửi."
CLOSED = "Bạn không đăng ký được đề tài này."


def free_topic(session, lecturer="gv02"):
    owner = UserDB(session).read_by_email(f"{lecturer}@fit.test")
    query = select(Topic).where(
        Topic.lecturer_id == owner.id,
        Topic.status == TopicStatus.APPROVED,
        Topic.student_id.is_(None),
        Topic.period_id == PeriodDB(session).current().id,
    )
    return session.scalars(query.order_by(Topic.id)).first()


def form_of(session, account):
    student = UserDB(session).read_by_email(f"{account}@fit.test")
    return EnrollmentDB(session).read_of(PeriodDB(session).current(), student).registration


def attach(client, file):
    return client.put(f"{MINE}/transcript", files={"file": file})


def test_student_registers_and_the_lecturer_is_told(client_as, session, sample_file, ink):
    student, topic = client_as("sv01"), free_topic(session)
    assert student.get(MINE).json() is None

    reply = student.post("/api/registrations", json={"topic_id": topic.id})
    assert reply.status_code == 201
    form = reply.json()
    assert (form["kind"], form["code"], form["status"]) == ("registration", "Mẫu 1", "Nháp")
    assert (form["topic"]["title"], form["student"]["name"]) == (topic.title, "Nguyễn Hoàng An")
    assert [item["role"] for item in form["supervisors"]] == ["GVHD chính"]
    assert [item["state"] for item in form["levels"]] == ["next", "next", "next"]
    assert form["content"]["transcript"] is False

    form = attach(student, sample_file("bang_diem.pdf")).json()
    assert form["content"]["transcript"] is True
    assert form["files"] == [{"key": "transcript", "name": "Bang_diem_49.01.104.901.pdf"}]
    assert session.scalars(select(Email)).all() == []

    form = student.post(f"{MINE}/submit", json={"signature": ink}).json()
    assert form["status"] == "Chờ GVHD chính"
    assert [item["state"] for item in form["levels"]] == ["waiting", "next", "next"]
    email = session.scalars(select(Email)).one()
    assert email.recipient.email == "gv02@fit.test"
    assert email.subject == "Mẫu chờ xác nhận: Phiếu đăng ký đề tài của Nguyễn Hoàng An"
    assert f"/approvals/{form['id']}" in email.body
    log = session.scalars(select(ActivityLog)).one()
    assert (log.action, log.user.email) == ("Ký mẫu", "sv01@fit.test")
    assert log.content == "Mẫu 1. Phiếu đăng ký đề tài của Nguyễn Hoàng An"


def test_registered_topic_is_shown_as_taken(client_as, session, ink):
    topic = free_topic(session, "gv01")
    assert form_of(session, "sv03").topic_id == topic.id
    form_of(session, "sv03").transcript = "bang_diem.pdf"
    client_as("sv03").post(f"{MINE}/submit", json={"signature": ink})
    listed = client_as("sv01").get("/api/topics/open").json()["topics"]
    assert next(item for item in listed if item["id"] == topic.id)["taken"] is True


def test_returned_form_moves_to_another_topic_and_starts_over(client_as, session, ink):
    student, topic = client_as("sv07"), free_topic(session, "gv04")
    before = student.get(MINE).json()
    assert [item["state"] for item in before["levels"]] == ["rejected", "next", "next"]

    changed = student.put(MINE, json={"topic_id": topic.id}).json()
    assert (changed["topic"]["id"], changed["status"]) == (topic.id, "Không đồng ý")
    form = student.post(f"{MINE}/submit", json={"signature": ink}).json()
    assert form["status"] == "Chờ GVHD chính"
    assert [item["state"] for item in form["levels"]] == ["waiting", "next", "next"]
    assert session.scalars(select(Email)).one().recipient.email == "gv04@fit.test"


def test_only_one_registration_per_student(client_as, session):
    for account in ("sv03", "sv04", "sv07"):
        body = {"topic_id": free_topic(session, "gv04").id}
        refused(client_as(account).post("/api/registrations", json=body), 409, TAKEN)


def test_topic_of_another_student_is_refused(client_as, session):
    body = {"topic_id": form_of(session, "sv04").topic_id}
    message = "Đề tài này đã có SV đăng ký."
    refused(client_as("sv01").post("/api/registrations", json=body), 409, message)
    refused(client_as("sv03").put(MINE, json=body), 409, message)


def test_topics_that_cannot_be_chosen(client_as, session):
    student = client_as("sv01")
    query = select(Topic).where(Topic.period_id == PeriodDB(session).current().id)
    topics = session.scalars(query).all()
    waiting = next(item for item in topics if item.status == TopicStatus.WAITING)
    rejected = next(item for item in topics if item.status == TopicStatus.REJECTED)
    proposed = next(item for item in topics if item.student_id)
    withdrawn = free_topic(session, "gv04")
    withdrawn.status = TopicStatus.WITHDRAWN
    old = session.scalars(select(Topic).where(Topic.period_id != waiting.period_id)).first()
    session.flush()
    for topic in (waiting, rejected, proposed, withdrawn, old):
        body = {"topic_id": topic.id}
        refused(student.post("/api/registrations", json=body), 409, CLOSED)
    body = {"topic_id": proposed.id}
    assert client_as("sv02").post("/api/registrations", json=body).status_code == 201


def test_unknown_topic(client_as):
    reply = client_as("sv01").post("/api/registrations", json={"topic_id": 999999})
    refused(reply, 404, "Không tìm thấy đề tài.")


def test_transcript_is_needed_before_sending(client_as, ink):
    reply = client_as("sv03").post(f"{MINE}/submit", json={"signature": ink})
    refused(reply, 422, "Hãy tải lên bảng điểm trước khi gửi.")


@pytest.mark.parametrize(
    ("signature", "message"),
    [
        (None, "Hãy ký trước khi gửi."),
        ("", "Hãy ký trước khi gửi."),
        ("chữ ký", "Ảnh chữ ký không hợp lệ. Hãy ký lại."),
        ("data:image/png;base64,!!!", "Ảnh chữ ký không hợp lệ. Hãy ký lại."),
        ("data:image/png;base64,iVBORw0KGgo=", "Ảnh chữ ký không hợp lệ. Hãy ký lại."),
        ("data:image/png;base64," + "A" * 400_000, "Ảnh chữ ký không hợp lệ. Hãy ký lại."),
    ],
)
def test_signature_is_needed_before_sending(client_as, sample_file, signature, message):
    student = client_as("sv03")
    attach(student, sample_file("bang_diem.pdf"))
    refused(student.post(f"{MINE}/submit", json={"signature": signature}), 422, message)
    assert student.get(MINE).json()["status"] == "Nháp"


def test_sending_stops_at_the_deadline(client_as, session, sample_file, ink, at):
    period = PeriodDB(session).current()
    due_at = DeadlineDB(session).read_one(period, DeadlineName.REGISTRATION).due_at
    student = client_as("sv03")
    attach(student, sample_file("bang_diem.pdf"))
    at((due_at + timedelta(seconds=1)).isoformat())
    refused(
        student.post(f"{MINE}/submit", json={"signature": ink}), 409, "Đã qua hạn đăng ký đề tài."
    )
    assert student.get(MINE).json()["content"]["deadline"]["locked"] is True
    at(due_at.isoformat())
    assert student.post(f"{MINE}/submit", json={"signature": ink}).status_code == 200


@pytest.mark.parametrize("account", ["sv04", "sv05", "sv08"])
def test_sent_form_cannot_change(client_as, session, sample_file, ink, account):
    student = client_as(account)
    body = {"topic_id": free_topic(session, "gv04").id}
    refused(student.put(MINE, json=body), 409, SENT)
    refused(attach(student, sample_file("bang_diem.pdf")), 409, SENT)
    refused(student.post(f"{MINE}/submit", json={"signature": ink}), 409, SENT)


def test_transcript_may_be_pdf_or_picture(client_as, sample_file):
    student = client_as("sv03")
    name = attach(student, ("bang_diem.png", sample_file("chu_ky_1.png")[1])).json()["files"]
    assert name == [{"key": "transcript", "name": "Bang_diem_49.01.104.903.png"}]
    message = "Tệp không đúng định dạng .pdf, .jpg, .png."
    refused(attach(student, sample_file("de_cuong.docx")), 422, message)
    assert student.get(MINE).json()["files"] == name


def test_changing_needs_a_registration(client_as, session, sample_file, ink):
    student, message = client_as("sv01"), "Bạn chưa đăng ký đề tài."
    refused(student.put(MINE, json={"topic_id": free_topic(session).id}), 404, message)
    refused(attach(student, sample_file("bang_diem.pdf")), 404, message)
    refused(student.post(f"{MINE}/submit", json={"signature": ink}), 404, message)


def test_only_students_of_the_period_register(client_as):
    assert client_as("gv01").get(MINE).status_code == 403
    refused(client_as("cu01").get(MINE), 409, "Bạn chưa có trong đợt khóa luận này.")


def test_two_students_sending_for_one_topic(race, sample_file, ink):
    with race.sessions.begin() as session:
        topic_id = free_topic(session).id
    clients = [race.sign_in("sv01"), race.sign_in("sv02")]
    for client in clients:
        assert client.post("/api/registrations", json={"topic_id": topic_id}).status_code == 201
        assert attach(client, sample_file("bang_diem.pdf")).status_code == 200
    lock = f'SELECT 1 FROM "Đề tài" WHERE "mã đề tài" = {topic_id} FOR UPDATE'
    replies = race.collide(
        lock,
        *(lambda c=client: c.post(f"{MINE}/submit", json={"signature": ink}) for client in clients),
    )
    assert sorted(reply.status_code for reply in replies) == [200, 409]
    loser = next(reply for reply in replies if reply.status_code == 409)
    assert loser.json()["detail"] == "Đề tài này đã có SV đăng ký."


def test_topic_withdrawn_while_a_student_sends(race, sample_file, ink):
    with race.sessions.begin() as session:
        topic_id = free_topic(session).id
    student, lecturer = race.sign_in("sv01"), race.sign_in("gv02")
    student.post("/api/registrations", json={"topic_id": topic_id})
    attach(student, sample_file("bang_diem.pdf"))
    lock = f'SELECT 1 FROM "Đề tài" WHERE "mã đề tài" = {topic_id} FOR UPDATE'
    replies = race.collide(
        lock,
        lambda: student.post(f"{MINE}/submit", json={"signature": ink}),
        lambda: lecturer.delete(f"/api/topics/{topic_id}"),
    )
    assert sorted(reply.status_code for reply in replies) in ([200, 409], [204, 409])
