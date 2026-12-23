from datetime import timedelta

import pytest

from app.data.period import EnrollmentDB, PeriodDB
from app.data.user import UserDB

TITLE = "Phân loại ảnh viễn thám"


def draft(client, **changes):
    return {
        "title": TITLE,
        "description": "So sánh hai mô hình trên bộ ảnh mở.",
        "department_id": client.get("/api/auth/me").json()["department"]["id"],
        **changes,
    }


def titles(client, path):
    reply = client.get(f"/api/topics/{path}").json()
    return [topic["title"] for topic in (reply["topics"] if path == "open" else reply)]


def with_status(client, status, path="mine"):
    return next(t for t in client.get(f"/api/topics/{path}").json() if t["status"] == status)


def topic_of(session, account):
    student = UserDB(session).read_by_email(f"{account}@fit.test")
    return EnrollmentDB(session).read_of(PeriodDB(session).current(), student).registration.topic


def owner_of(topic):
    return topic.lecturer.email.removesuffix("@fit.test")


def refused(reply, status, message):
    assert (reply.status_code, reply.json()) == (status, {"detail": message})


def test_lecturer_sees_only_own_topics_of_the_current_period(client_as):
    topics = client_as("gv01").get("/api/topics/mine").json()
    assert {topic["lecturer"]["email"] for topic in topics} == {"gv01@fit.test"}
    assert len(topics) == 9
    assert sum(topic["taken"] for topic in topics) == 7


def test_new_topic_goes_from_lecturer_to_department_to_students(client_as):
    lecturer, head, student = client_as("gv05"), client_as("bm01"), client_as("sv01")
    reply = lecturer.post("/api/topics", json=draft(lecturer))
    assert reply.status_code == 201
    topic = reply.json()
    assert (topic["status"], topic["taken"], topic["student"]) == ("Chờ duyệt", False, None)
    assert topic["department"]["name"] == "Khoa học Máy tính"
    assert TITLE in titles(lecturer, "mine")
    assert TITLE in titles(head, "reviews")
    assert TITLE not in titles(student, "open")

    reply = head.post(f"/api/topics/{topic['id']}/review", json={"approve": True})
    assert (reply.json()["status"], reply.json()["comment"]) == ("Đã duyệt", None)
    assert TITLE in titles(student, "open")


def test_lecturer_may_choose_another_department(client_as):
    lecturer = client_as("gv05")
    other = client_as("bm02").get("/api/auth/me").json()["department"]["id"]
    lecturer.post("/api/topics", json=draft(lecturer, department_id=other))
    assert TITLE in titles(client_as("bm02"), "reviews")
    assert TITLE not in titles(client_as("bm01"), "reviews")


def test_proposed_topic_is_shown_only_to_its_student(client_as):
    lecturer = client_as("gv05")
    students = lecturer.get("/api/topics/students").json()
    proposer = next(student for student in students if student["code"].endswith("903"))
    topic = lecturer.post("/api/topics", json=draft(lecturer, student_id=proposer["id"])).json()
    assert topic["student"] == proposer
    client_as("bm01").post(f"/api/topics/{topic['id']}/review", json={"approve": True})
    assert TITLE in titles(client_as("sv03"), "open")
    assert TITLE not in titles(client_as("sv01"), "open")


def test_sample_proposal_is_hidden_from_other_students(client_as):
    proposed = "Xây dựng ứng dụng tìm phòng trọ gần trường cho sinh viên"
    assert proposed in titles(client_as("sv02"), "open")
    assert proposed not in titles(client_as("sv01"), "open")


def test_only_students_without_a_topic_can_be_proposers(client_as, session):
    lecturer = client_as("gv05")
    codes = [item["code"][-2:] for item in lecturer.get("/api/topics/students").json()]
    assert codes == ["01", "02", "03", "07"]
    message = "SV này đã có đề tài hoặc không có trong đợt khóa luận."
    for account in ("sv04", "cu01"):
        student = UserDB(session).read_by_email(f"{account}@fit.test")
        body = draft(lecturer, student_id=student.id)
        refused(lecturer.post("/api/topics", json=body), 422, message)


def test_students_see_approved_topics_and_who_is_taken(client_as, session):
    reply = client_as("sv04").get("/api/topics/open").json()
    own = topic_of(session, "sv04")
    assert reply["registration"] == {"topic_id": own.id, "status": "Chờ GVHD chính"}
    assert {topic["status"] for topic in reply["topics"]} == {"Đã duyệt"}
    taken = {topic["id"]: topic["taken"] for topic in reply["topics"]}
    assert taken[own.id] is True
    assert taken[topic_of(session, "sv07").id] is False
    assert client_as("sv01").get("/api/topics/open").json()["registration"] is None


def test_student_outside_the_period(client_as):
    reply = client_as("cu01").get("/api/topics/open")
    refused(reply, 409, "Bạn chưa có trong đợt khóa luận này.")


def test_editing_keeps_an_approved_topic_approved(client_as, session):
    topic = topic_of(session, "sv03")
    body = {"title": f"  {TITLE}  ", "description": "Mô tả mới."}
    reply = client_as("gv01").put(f"/api/topics/{topic.id}", json=body)
    assert reply.status_code == 200
    assert (reply.json()["title"], reply.json()["status"]) == (TITLE, "Đã duyệt")
    assert TITLE in titles(client_as("sv01"), "open")


def test_rejected_topic_waits_again_only_after_resubmitting(client_as):
    lecturer, head = client_as("gv01"), client_as("bm01")
    topic = with_status(lecturer, "Không duyệt")
    path = f"/api/topics/{topic['id']}"
    body = {"title": TITLE, "description": "Mô tả mới."}
    assert lecturer.put(path, json=body).json()["status"] == "Không duyệt"

    again = lecturer.post(f"{path}/resubmit").json()
    assert (again["status"], again["comment"]) == ("Chờ duyệt", topic["comment"])

    comment = {"approve": False, "comment": " Còn rộng. "}
    assert head.post(f"{path}/review", json=comment).json()["comment"] == "Còn rộng."


@pytest.mark.parametrize("account", ["sv04", "sv05", "sv06", "sv08"])
def test_registered_topic_cannot_change(client_as, session, account):
    topic = topic_of(session, account)
    client, path = client_as(owner_of(topic)), f"/api/topics/{topic.id}"
    body = {"title": TITLE, "description": "Mô tả mới."}
    message = "Đề tài đang có phiếu đăng ký nên không {} được."
    refused(client.put(path, json=body), 409, message.format("sửa"))
    refused(client.delete(path), 409, message.format("gỡ"))


@pytest.mark.parametrize("account", ["sv03", "sv07"])
def test_draft_and_returned_registrations_do_not_hold_the_topic(client_as, session, account):
    topic = topic_of(session, account)
    client, path = client_as(owner_of(topic)), f"/api/topics/{topic.id}"
    body = {"title": TITLE, "description": "Mô tả mới."}
    assert client.put(path, json=body).status_code == 200
    assert client.delete(path).status_code == 204
    assert topic_of(session, account).status == "Đã gỡ"


def test_withdrawn_topic_leaves_every_list(client_as, session):
    topic = topic_of(session, "sv03")
    accounts = (("gv01", "mine"), ("bm01", "reviews"), ("sv01", "open"))
    assert all(topic.title in titles(client_as(name), path) for name, path in accounts)
    client_as("gv01").delete(f"/api/topics/{topic.id}")
    assert not any(topic.title in titles(client_as(name), path) for name, path in accounts)


def test_only_the_owner_changes_a_topic(client_as):
    path = f"/api/topics/{with_status(client_as('gv01'), 'Không duyệt')['id']}"
    other = client_as("gv02")
    assert other.put(path, json={"title": "A", "description": "B"}).status_code == 403
    assert other.post(f"{path}/resubmit").status_code == 403
    assert other.delete(path).status_code == 403


def test_only_the_responsible_department_reviews(client_as):
    topic = with_status(client_as("bm01"), "Chờ duyệt", "reviews")
    path = f"/api/topics/{topic['id']}/review"
    assert client_as("bm02").post(path, json={"approve": True}).status_code == 403


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"title": "  "}, "Hãy nhập tên đề tài."),
        ({"title": "a" * 501}, "Tên đề tài dài tối đa 500 ký tự."),
        ({"description": "\n"}, "Hãy nhập mô tả đề tài."),
        ({"department_id": None}, "Hãy chọn bộ môn phụ trách."),
        ({"department_id": 999}, "Hãy chọn bộ môn phụ trách."),
    ],
)
def test_input_is_checked_when_adding(client_as, changes, message):
    client = client_as("gv05")
    refused(client.post("/api/topics", json=draft(client, **changes)), 422, message)


def test_input_is_checked_when_editing(client_as, session):
    path = f"/api/topics/{topic_of(session, 'sv03').id}"
    body = {"title": "", "description": "Mô tả mới."}
    refused(client_as("gv01").put(path, json=body), 422, "Hãy nhập tên đề tài.")


def test_title_may_have_500_characters(client_as):
    client = client_as("gv05")
    reply = client.post("/api/topics", json=draft(client, title="ề" * 500))
    assert reply.status_code == 201


def test_only_rejected_topics_are_resubmitted(client_as, session):
    path = f"/api/topics/{topic_of(session, 'sv03').id}/resubmit"
    refused(client_as("gv01").post(path), 409, "Đề tài này không cần gửi lại.")


@pytest.mark.parametrize("comment", [None, "", "   "])
def test_rejecting_needs_a_comment(client_as, comment):
    head = client_as("bm01")
    path = f"/api/topics/{with_status(head, 'Chờ duyệt', 'reviews')['id']}/review"
    reply = head.post(path, json={"approve": False, "comment": comment})
    refused(reply, 422, "Hãy nhập ý kiến khi không duyệt.")


def test_topic_is_reviewed_once(client_as):
    head = client_as("bm01")
    path = f"/api/topics/{with_status(head, 'Chờ duyệt', 'reviews')['id']}/review"
    assert head.post(path, json={"approve": True}).status_code == 200
    refused(head.post(path, json={"approve": True}), 409, "Đề tài này đã được xử lý.")


def test_unknown_topic(client_as):
    refused(client_as("gv01").delete("/api/topics/999999"), 404, "Không tìm thấy đề tài.")


@pytest.mark.parametrize(
    ("account", "path"),
    [("sv01", "mine"), ("sv01", "students"), ("gv01", "reviews"), ("gv01", "open")],
)
def test_wrong_role(client_as, account, path):
    assert client_as(account).get(f"/api/topics/{path}").status_code == 403


def test_topics_of_an_ended_period_are_read_only(client_as, session, at):
    lecturer, head = client_as("gv01"), client_as("bm01")
    free = f"/api/topics/{topic_of(session, 'sv03').id}"
    rejected = f"/api/topics/{with_status(lecturer, 'Không duyệt')['id']}"
    waiting = f"/api/topics/{with_status(head, 'Chờ duyệt', 'reviews')['id']}"
    last = PeriodDB(session).current().last_deadline()
    at((last.due_at + timedelta(seconds=1)).isoformat())
    body = {"title": TITLE, "description": "Mô tả mới."}
    message = "Đợt khóa luận đã kết thúc nên không sửa được."
    refused(lecturer.put(free, json=body), 409, message)
    refused(lecturer.delete(free), 409, message)
    refused(lecturer.post(f"{rejected}/resubmit"), 409, message)
    refused(head.post(f"{waiting}/review", json={"approve": True}), 409, message)


def test_no_open_period(client_as, session):
    period = PeriodDB(session).current()
    period.ended_on = period.deadlines[0].due_at.date()
    session.flush()
    refused(client_as("gv01").get("/api/topics/mine"), 409, "Chưa có đợt khóa luận đang mở.")
