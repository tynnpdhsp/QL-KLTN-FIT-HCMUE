from datetime import timedelta
from io import BytesIO

import pytest
from docx import Document
from sqlalchemy import select

from app.business.change import TopicChange
from app.business.log import ActivityLog, Email
from app.data.form import FormDB
from app.data.period import PeriodDB
from tests.test_answered_forms import find
from tests.test_forms import confirm, signatures, states, waiting_of
from tests.test_progress import enrollment_of
from tests.test_registrations import form_of
from tests.test_topics import refused
from tests.test_withdrawals import withdraw

MINE = "/api/topic-changes/mine"
NEW = {
    "title": "Phân loại văn bản hành chính tiếng Việt",
    "description": "Thu hẹp phạm vi từ báo chí sang văn bản hành chính.",
}
SENT = "Biểu mẫu này đã được gửi."
REGISTER_FIRST = "Bạn lập phiếu thay đổi đề tài sau khi phiếu đăng ký được BCN Khoa đồng ý."


def change(client, ink, **more):
    client.put(MINE, json={**NEW, **more})
    return client.post(f"{MINE}/submit", json={"signature": ink})


def pass_all(client_as, form_id, ink, *accounts):
    for account in accounts:
        reply = confirm(client_as(account), form_id, ink)
        assert reply.status_code == 200, reply.text
    return reply.json()


def words(client, form_id):
    file = client.get(f"/api/forms/{form_id}/files/completed")
    document = Document(BytesIO(file.content))
    cells = [cell.text for row in document.tables[1].rows for cell in row.cells]
    return document, "\n".join(item.text for item in document.paragraphs), cells


def test_blank_form_carries_the_current_topic(client_as, session):
    state = client_as("sv12").get(MINE).json()
    assert (state["form"], state["earlier"]) == (None, [])
    blank, topic = state["blank"], form_of(session, "sv12").topic
    assert (blank["id"], blank["kind"], blank["code"], blank["status"]) == (
        None,
        "topic_change",
        "Mẫu 1.1",
        "Nháp",
    )
    assert (blank["topic"]["title"], blank["student"]["name"]) == (topic.title, "Mai Thảo Nguyên")
    assert [item["name"] for item in blank["supervisors"]] == ["Trần Quốc Bảo"]
    assert blank["content"] == {"new_title": None, "new_description": None}
    assert session.scalars(select(TopicChange).where(TopicChange.topic_id == topic.id)).all() == []


@pytest.mark.parametrize("account", ["sv01", "sv04", "sv06", "sv07"])
def test_change_needs_an_approved_registration(client_as, ink, account):
    student = client_as(account)
    assert student.get(MINE).json() is None
    refused(student.put(MINE, json=NEW), 409, REGISTER_FIRST)
    refused(student.post(f"{MINE}/submit", json={"signature": ink}), 409, REGISTER_FIRST)


@pytest.mark.parametrize("account", ["sv08", "sv12", "sv15", "sv17", "sv18"])
def test_change_is_open_until_the_period_ends(client_as, ink, account):
    assert change(client_as(account), ink).json()["status"] == "Chờ GVHD chính"


def test_draft_is_kept_and_seen_only_by_the_student(client_as, session):
    student = client_as("sv12")
    form = student.put(MINE, json={"title": "  Tên mới  ", "description": ""}).json()
    assert (form["status"], form["content"]) == (
        "Nháp",
        {"new_title": "Tên mới", "new_description": ""},
    )
    state = student.get(MINE).json()
    assert (state["form"]["id"], state["blank"]) == (form["id"], None)
    assert student.put(MINE, json=NEW).json()["id"] == form["id"]
    assert client_as("gv01").get(f"/api/forms/{form['id']}").status_code == 403
    assert session.scalars(select(Email)).all() == []


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"title": " "}, "Hãy nhập tên đề tài mới."),
        ({"description": "\n"}, "Hãy nhập mô tả đề tài mới."),
    ],
)
def test_title_and_description_are_needed(client_as, ink, body, message):
    refused(change(client_as("sv12"), ink, **body), 422, message)
    assert client_as("sv12").get(MINE).json()["form"]["status"] == "Nháp"


def test_long_title_is_refused(client_as):
    reply = client_as("sv12").put(MINE, json={**NEW, "title": "a" * 501})
    refused(reply, 422, "Tên đề tài dài tối đa 500 ký tự.")
    assert client_as("sv12").get(MINE).json()["form"] is None


def test_something_must_change(client_as, session, ink):
    topic = form_of(session, "sv12").topic
    same = {"title": f" {topic.title} ", "description": topic.description}
    message = "Tên và mô tả mới giống đề tài hiện tại."
    refused(change(client_as("sv12"), ink, **same), 422, message)
    same["description"] = "Chỉ đổi mô tả."
    assert change(client_as("sv12"), ink, **same).status_code == 200


def test_signature_is_needed(client_as):
    refused(change(client_as("sv12"), None), 422, "Hãy ký trước khi gửi.")


def test_title_changes_only_after_the_dean_agrees(client_as, session, ink):
    topic, old = form_of(session, "sv12").topic, form_of(session, "sv12").topic.title
    form = change(client_as("sv12"), ink).json()
    assert states(form) == ["waiting", "next", "next"]
    assert [level["name"] for level in form["levels"]] == ["GVHD chính", "Bộ môn", "BCN Khoa"]
    pass_all(client_as, form["id"], ink, "gv01", "bm01")
    session.refresh(topic)
    assert topic.title == old

    done = pass_all(client_as, form["id"], ink, "bcnkhoa")
    session.refresh(topic)
    assert (topic.title, topic.description) == (NEW["title"], NEW["description"])
    assert (done["status"], done["topic"]["title"]) == ("Hoàn thành", old)
    assert done["content"]["new_title"] == NEW["title"]


def test_printed_form_carries_both_titles(client_as, session, ink):
    old = form_of(session, "sv17").topic.title
    form = change(client_as("sv17"), ink).json()
    assert [level["name"] for level in form["levels"]] == [
        "GVHD chính",
        "GVHD phụ",
        "Bộ môn",
        "BCN Khoa",
    ]
    done = pass_all(client_as, form["id"], ink, "gv01", "gv05", "bm01", "bcnkhoa")
    assert done["files"] == [{"key": "completed", "name": "Mau_1_1_49.01.104.917.docx"}]
    document, text, cells = words(client_as("sv17"), form["id"])
    assert f"Tên đề tài đã đăng kí thực hiện: {old}" in text
    assert f"Tên đề tài mới: {NEW['title']}" in text
    assert text.count("Giảng viên hướng dẫn: Trần Quốc Bảo; Bùi Đức Trí") == 2
    assert "TẠ THANH TÂM" in text and "{{" not in text and "None" not in text
    assert "Trần Quốc Bảo" in cells[0] and "Bùi Đức Trí" in cells[0] and "Tạ Thanh Tâm" in cells[1]
    assert "Lý Gia Khánh" in cells[2] and "Phạm Thị Thu Hà" in cells[3]
    assert len(document.inline_shapes) == 5


def test_completed_forms_keep_the_old_title(client_as, session, ink):
    registration, old = form_of(session, "sv12"), form_of(session, "sv12").topic.title
    form = change(client_as("sv12"), ink).json()
    pass_all(client_as, form["id"], ink, "gv01", "bm01", "bcnkhoa")
    student = client_as("sv12")
    assert student.get("/api/registrations/mine").json()["topic"]["title"] == old
    assert student.get("/api/outlines/mine").json()["topic"]["title"] == old
    _, text, _ = words(student, registration.id)
    assert old in text and NEW["title"] not in text
    assert student.get("/api/home").json()["thesis"]["topic"] == NEW["title"]
    listed = client_as("gv01").get("/api/topics/mine").json()
    assert NEW["title"] in [item["title"] for item in listed]


def test_forms_still_waiting_take_the_new_title(client_as, session, ink):
    form = change(client_as("sv09"), ink).json()
    pass_all(client_as, form["id"], ink, "gv02", "bm02", "bcnkhoa")
    outline = client_as("sv09").get("/api/outlines/mine").json()
    assert (outline["status"], outline["topic"]["title"]) == ("Chờ GVHD chính", NEW["title"])
    done = pass_all(client_as, outline["id"], ink, "gv02", "bm02", "bcnkhoa")
    assert done["topic"]["title"] == NEW["title"]


def test_people_are_emailed(client_as, session, ink):
    form = change(client_as("sv12"), ink).json()
    [email] = session.scalars(select(Email)).all()
    assert (email.recipient.email, email.subject) == (
        "gv01@fit.test",
        "Biểu mẫu chờ xác nhận: Phiếu thay đổi đề tài của Mai Thảo Nguyên",
    )
    pass_all(client_as, form["id"], ink, "gv01", "bm01", "bcnkhoa")
    last = session.scalars(select(Email).order_by(Email.id.desc())).first()
    assert (last.recipient.email, last.subject) == (
        "sv12@fit.test",
        "Phiếu thay đổi đề tài: BCN Khoa đồng ý",
    )
    assert f"Tên đề tài: {NEW['title']}." in last.body
    assert f"/topic-change?form={form['id']}" in last.body
    actions = [log.action for log in session.scalars(select(ActivityLog).order_by(ActivityLog.id))]
    assert actions == ["Ký biểu mẫu", "Xác nhận biểu mẫu", "Xác nhận biểu mẫu", "Xác nhận biểu mẫu"]


def test_returned_form_is_edited_and_starts_over(client_as, ink):
    student = client_as("sv12")
    form_id = change(student, ink).json()["id"]
    confirm(client_as("gv01"), form_id, ink)
    confirm(client_as("bm01"), form_id, ink, agree=False, comment="Tên còn rộng.")
    state = student.get(MINE).json()
    assert (state["form"]["status"], state["blank"]) == ("Không đồng ý", None)
    again = change(student, ink, title="Phân loại công văn đến").json()
    assert (again["id"], again["status"], states(again)) == (
        form_id,
        "Chờ GVHD chính",
        ["waiting", "next", "next"],
    )
    assert again["content"]["new_title"] == "Phân loại công văn đến"


def test_only_one_unfinished_form(client_as, ink):
    student = client_as("sv28")
    form = student.get(MINE).json()["form"]
    assert form["status"] == "Chờ GVHD chính"
    refused(student.put(MINE, json=NEW), 409, SENT)
    refused(student.post(f"{MINE}/submit", json={"signature": ink}), 409, SENT)
    pass_all(client_as, form["id"], ink, "gv06", "bm02", "bcnkhoa")
    state = student.get(MINE).json()
    assert (state["form"]["status"], state["blank"]["topic"]["title"]) == (
        "Hoàn thành",
        form["content"]["new_title"],
    )
    second = change(student, ink).json()
    assert second["id"] != form["id"]
    state = student.get(MINE).json()
    assert (state["form"]["id"], state["blank"]) == (second["id"], None)
    [earlier] = state["earlier"]
    assert (earlier["id"], earlier["old_title"], earlier["new_title"]) == (
        form["id"],
        form["topic"]["title"],
        form["content"]["new_title"],
    )


def test_sample_change_is_complete(client_as, session):
    student = client_as("sv30")
    form = student.get(MINE).json()["form"]
    assert form["topic"]["title"] == "Xây dựng ứng dụng học tiếng Anh chuyên ngành"
    assert form_of(session, "sv30").topic.title == form["content"]["new_title"]
    registration = student.get("/api/registrations/mine").json()
    assert registration["topic"]["title"] == form["topic"]["title"]
    sent = student.get("/api/forms/mine").json()
    assert [item["code"] for item in sent] == ["Mẫu 1", "Mẫu 2.1", "Mẫu 1.1", "Mẫu 1.2"]


def test_form_is_withdrawn_before_the_first_opinion(client_as, session, ink):
    student = client_as("sv28")
    form_id = student.get(MINE).json()["form"]["id"]
    reply = withdraw(student, form_id)
    assert (reply.status_code, reply.json()["status"]) == (200, "Nháp")
    refused(
        client_as("gv06").get(f"/api/forms/{form_id}"), 403, "SV đã rút biểu mẫu này về để sửa."
    )
    assert change(student, ink).json()["id"] == form_id
    confirm(client_as("gv06"), form_id, ink)
    refused(withdraw(student, form_id), 409, "GVHD chính đã cho ý kiến nên không rút được.")


def test_nothing_is_sent_or_withdrawn_after_the_period(client_as, session, at, ink):
    form_id = client_as("sv28").get(MINE).json()["form"]["id"]
    last = PeriodDB(session).current().last_deadline()
    at((last.due_at + timedelta(seconds=1)).isoformat())
    message = "Đợt khóa luận đã kết thúc nên không rút được."
    refused(withdraw(client_as("sv28"), form_id), 409, message)
    refused(change(client_as("sv12"), ink), 409, "Chưa có đợt khóa luận đang mở.")


@pytest.mark.parametrize(
    ("account", "status"),
    [
        ("sv28", 200),
        ("gv06", 200),
        ("bm02", 200),
        ("bcnkhoa", 200),
        ("quantri", 200),
        ("gv01", 403),
        ("bm01", 403),
        ("sv12", 403),
        ("thukykhoa", 403),
    ],
)
def test_who_sees_a_change(client_as, account, status):
    form_id = client_as("sv28").get(MINE).json()["form"]["id"]
    assert client_as(account).get(f"/api/forms/{form_id}").status_code == status


def test_approvers_find_the_form_in_their_lists(client_as, ink):
    lecturer, form_id = client_as("gv06"), client_as("sv28").get(MINE).json()["form"]["id"]
    row = next(item for item in waiting_of(lecturer) if item["id"] == form_id)
    assert (row["name"], row["level"]) == ("Phiếu thay đổi đề tài", "GVHD chính")
    confirm(lecturer, form_id, ink)
    assert find(lecturer, form_id)["status"] == "Chờ Bộ môn"
    assert form_id in [item["id"] for item in waiting_of(client_as("bm02"))]


def test_form_carries_every_signature(client_as, ink):
    form = change(client_as("sv12"), ink).json()
    done = pass_all(client_as, form["id"], ink, "gv01", "bm01", "bcnkhoa")
    assert signatures(done) == [ink] * 4


def test_only_students_change_topics(client_as):
    assert client_as("gv01").get(MINE).status_code == 403
    assert client_as("gv01").put(MINE, json=NEW).status_code == 403


def test_two_drafts_saved_at_once(race):
    with race.sessions.begin() as session:
        enrollment_id = enrollment_of(session, "sv12").id
    client = race.sign_in("sv12")
    replies = race.collide(
        f"SELECT 1 FROM enrollments WHERE id = {enrollment_id} FOR UPDATE",
        *(lambda t=title: client.put(MINE, json={**NEW, "title": t}) for title in ("Một", "Hai")),
    )
    assert [reply.status_code for reply in replies] == [200, 200]
    with race.sessions() as session:
        saved = FormDB(session).read_changes(enrollment_of(session, "sv12"))
        assert len(saved) == 1
