from datetime import timedelta
from io import BytesIO

import pytest
from docx import Document
from sqlalchemy import select

from app.business.form import Approval
from app.business.log import ActivityLog, Email
from app.business.outline import OutlineMinutes
from app.business.status import RoleName
from app.business.supervisor import Supervisor
from app.business.user import Role, User
from app.config import settings
from app.data.period import PeriodDB
from tests.test_registrations import MINE, attach, form_of, free_topic
from tests.test_topics import refused

GONE = "Biểu mẫu này không còn chờ bạn xác nhận."


def waiting_of(client):
    return client.get("/api/forms/waiting").json()


def outline_waiting(client):
    return next(item for item in waiting_of(client) if item["name"] == "Đề cương")


def confirm(client, form_id, ink, agree=True, comment=None, **more):
    body = {"agree": agree, "comment": comment, "signature": ink, **more}
    return client.post(f"/api/forms/{form_id}/approvals", json=body)


def states(form):
    return [item["state"] for item in form["levels"]]


def test_each_person_sees_only_what_waits_for_them(client_as, session):
    form = form_of(session, "sv04")
    [item] = waiting_of(client_as("gv01"))
    assert (item["id"], item["name"], item["level"]) == (
        form.id,
        "Phiếu đăng ký đề tài",
        "GVHD chính",
    )
    assert (item["student"], item["topic"]) == ("Phạm Thùy Dương", form.topic.title)
    assert item["submitted_at"] == form.submitted_at.isoformat()
    assert form.id not in [item["id"] for item in waiting_of(client_as("gv02"))]


def test_longest_waiting_form_comes_first(client_as, session, sample_file, ink):
    resent, student = form_of(session, "sv03"), client_as("sv03")
    attach(student, sample_file("bang_diem.pdf"))
    student.post(f"{MINE}/submit", json={"signature": ink})
    waiting = [item["id"] for item in waiting_of(client_as("gv01"))]
    assert waiting == [form_of(session, "sv04").id, resent.id]
    assert resent.id < waiting[0]


def test_registration_passes_every_level_and_is_printed(client_as, session, ink):
    form = form_of(session, "sv05")
    before = len(session.scalars(select(Approval).where(Approval.form_id == form.id)).all())
    reply = confirm(client_as("bm01"), form.id, ink, comment="Bộ môn đồng ý với <đề tài> A & B.")
    assert (reply.status_code, reply.json()["status"]) == (200, "Chờ BCN Khoa")
    assert states(reply.json()) == ["agreed", "agreed", "waiting"]
    assert reply.json()["can_approve"] is False

    done = confirm(client_as("bcnkhoa"), form.id, ink).json()
    assert (done["status"], states(done)) == ("Hoàn thành", ["agreed"] * 3)
    after = len(session.scalars(select(Approval).where(Approval.form_id == form.id)).all())
    assert after - before == 2

    printed = {"key": "completed", "name": "Mau_1_49.01.104.905.docx"}
    assert printed in done["files"]
    file = client_as("sv05").get(f"/api/forms/{form.id}/files/completed")
    assert file.status_code == 200
    document = Document(BytesIO(file.content))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    cells = [cell.text for row in document.tables[1].rows for cell in row.cells]
    assert "VÕ MINH ĐỨC" in text and form.topic.title in text and "Trần Quốc Bảo" in text
    assert "{{" not in text and "None" not in text
    assert "Võ Minh Đức" in cells[1]
    assert "Bộ môn đồng ý với <đề tài> A & B." in cells[2] and "Lý Gia Khánh" in cells[2]
    assert "Đồng ý." in cells[3] and "Phạm Thị Thu Hà" in cells[3]
    assert len(document.inline_shapes) == 4


def signatures(form):
    return [form["signature"], *(level["signature"] for level in form["levels"])]


def test_form_carries_the_signatures_made_so_far(client_as, session, ink):
    form = form_of(session, "sv04")
    author, *approvers = signatures(client_as("gv01").get(f"/api/forms/{form.id}").json())
    assert author.startswith("data:image/png;base64,")
    assert approvers == [None] * 3
    agreed = confirm(client_as("gv01"), form.id, ink).json()
    assert signatures(agreed) == [author, ink, None, None]
    assert signatures(client_as("sv04").get(MINE).json()) == [author, ink, None, None]


def test_draft_and_returned_forms_carry_no_signature(client_as, session, ink):
    assert signatures(client_as("sv03").get(MINE).json()) == [None] * 4
    form = form_of(session, "sv05")
    confirm(client_as("bm01"), form.id, ink, agree=False, comment="Đề tài còn rộng.")
    assert signatures(client_as("sv05").get(MINE).json()) == [None] * 4


def test_form_opens_when_a_signature_file_is_lost(client_as, session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "storage_dir", tmp_path)
    reply = client_as("gv01").get(f"/api/forms/{form_of(session, 'sv04').id}")
    assert (reply.status_code, signatures(reply.json())) == (200, [None] * 4)


def test_form_carries_the_address_of_the_supervisor(client_as, session):
    form = client_as("sv04").get(MINE).json()
    assert form["supervisors"][0]["address"] == form_of(session, "sv04").topic.lecturer.address


def test_sample_forms_are_printed(client_as, session):
    for account in ("sv08", "sv17"):
        path = f"/api/forms/{form_of(session, account).id}/files/completed"
        file = client_as(account).get(path)
        pictures = 5 if account == "sv17" else 4
        assert len(Document(BytesIO(file.content)).inline_shapes) == pictures


def test_approvers_and_the_student_are_emailed(client_as, session, ink):
    form = form_of(session, "sv04")
    confirm(client_as("gv01"), form.id, ink, comment="Đồng ý hướng dẫn.")
    emails = session.scalars(select(Email).order_by(Email.id)).all()
    assert [(email.recipient.email, email.subject) for email in emails] == [
        ("bm01@fit.test", "Biểu mẫu chờ xác nhận: Phiếu đăng ký đề tài của Phạm Thùy Dương"),
        ("sv04@fit.test", "Phiếu đăng ký đề tài: GVHD chính đồng ý"),
    ]
    assert "Cấp tiếp theo là Bộ môn." in emails[1].body
    assert "Ý kiến: Đồng ý hướng dẫn." in emails[1].body
    log = session.scalars(select(ActivityLog)).one()
    assert (log.action, log.user.email) == ("Xác nhận biểu mẫu", "gv01@fit.test")
    assert log.content == (
        "Mẫu 1. Phiếu đăng ký đề tài của Phạm Thùy Dương. "
        "GVHD chính: Đồng ý. Ý kiến: Đồng ý hướng dẫn."
    )


def test_main_supervisor_is_recorded_when_agreeing(client_as, session, ink):
    form = form_of(session, "sv04")
    query = select(Supervisor).where(Supervisor.enrollment_id == form.enrollment_id)
    assert session.scalars(query).all() == []
    confirm(client_as("gv01"), form.id, ink)
    [supervisor] = session.scalars(query).all()
    assert (supervisor.role, supervisor.lecturer.email) == ("GVHD chính", "gv01@fit.test")


def test_returned_registration_starts_over(client_as, session, ink):
    form, student = form_of(session, "sv05"), client_as("sv05")
    query = select(Supervisor).where(Supervisor.enrollment_id == form.enrollment_id)
    assert len(session.scalars(query).all()) == 1

    reply = confirm(client_as("bm01"), form.id, ink, agree=False, comment="Đề tài còn rộng.")
    assert (reply.json()["status"], states(reply.json())) == (
        "Không đồng ý",
        ["agreed", "rejected", "next"],
    )
    assert session.scalars(query).all() == []
    email = session.scalars(select(Email)).one()
    assert (email.recipient.email, email.subject) == (
        "sv05@fit.test",
        "Phiếu đăng ký đề tài: Bộ môn không đồng ý",
    )

    again = student.post(f"{MINE}/submit", json={"signature": ink}).json()
    assert (again["status"], states(again)) == ("Chờ GVHD chính", ["waiting", "next", "next"])
    assert states(confirm(client_as("gv01"), form.id, ink).json()) == ["agreed", "waiting", "next"]
    assert len(session.scalars(query).all()) == 1


def test_registration_from_choosing_to_done(client_as, session, sample_file, ink):
    student = client_as("sv01")
    body = {"topic_id": free_topic(session, "gv01").id}
    form_id = student.post("/api/registrations", json=body).json()["id"]
    attach(student, sample_file("bang_diem.pdf"))
    student.post(f"{MINE}/submit", json={"signature": ink})
    for account in ("gv01", "bm01", "bcnkhoa"):
        assert form_id in [item["id"] for item in waiting_of(client_as(account))]
        assert confirm(client_as(account), form_id, ink).status_code == 200
    form = student.get(MINE).json()
    assert (form["status"], [item["key"] for item in form["files"]]) == (
        "Hoàn thành",
        ["transcript", "completed"],
    )
    file = student.get(f"/api/forms/{form_id}/files/completed").content
    assert len(Document(BytesIO(file)).inline_shapes) == 4


def test_only_the_waited_person_may_confirm(client_as, session, ink):
    form = form_of(session, "sv05")
    assert confirm(client_as("bm02"), form.id, ink).status_code == 403
    assert confirm(client_as("sv04"), form.id, ink).status_code == 403
    for account in ("gv01", "bcnkhoa", "quantri", "sv05"):
        refused(confirm(client_as(account), form.id, ink), 409, GONE)


def test_opinion_and_signature_are_checked(client_as, session, ink):
    form, lecturer = form_of(session, "sv04"), client_as("gv01")
    message = "Hãy nhập ý kiến khi không đồng ý."
    refused(confirm(lecturer, form.id, ink, agree=False, comment="  "), 422, message)
    refused(confirm(lecturer, form.id, None), 422, "Hãy ký trước khi gửi.")
    assert lecturer.get(f"/api/forms/{form.id}").json()["can_approve"] is True


def test_forms_are_confirmed_after_the_deadline_of_students(client_as, session, ink, at):
    due_at = PeriodDB(session).current().deadlines[0].due_at
    at((due_at + timedelta(days=1)).isoformat())
    assert confirm(client_as("gv01"), form_of(session, "sv04").id, ink).status_code == 200


def test_forms_of_an_ended_period_are_read_only(client_as, session, ink, at):
    form = form_of(session, "sv04")
    last = PeriodDB(session).current().last_deadline()
    at((last.due_at + timedelta(seconds=1)).isoformat())
    message = "Đợt khóa luận đã kết thúc nên không sửa được."
    refused(confirm(client_as("gv01"), form.id, ink), 409, message)
    refused(client_as("gv01").get("/api/forms/waiting"), 409, "Chưa có đợt khóa luận đang mở.")


@pytest.mark.parametrize(
    ("account", "status"),
    [
        ("sv04", 200),
        ("gv01", 200),
        ("bm01", 200),
        ("bcnkhoa", 200),
        ("quantri", 200),
        ("gv02", 403),
        ("bm02", 403),
        ("sv05", 403),
        ("thukykhoa", 403),
    ],
)
def test_who_sees_a_registration(client_as, session, account, status):
    form = form_of(session, "sv04")
    client = client_as(account)
    assert client.get(f"/api/forms/{form.id}").status_code == status
    assert client.get(f"/api/forms/{form.id}/files/transcript").status_code == status


def test_draft_is_seen_only_by_its_author(client_as, session):
    path = f"/api/forms/{form_of(session, 'sv03').id}"
    assert client_as("sv03").get(path).status_code == 200
    for account in ("gv01", "bm01", "bcnkhoa", "quantri"):
        assert client_as(account).get(path).status_code == 403


def test_missing_form_and_file(client_as, session):
    refused(client_as("gv01").get("/api/forms/999999"), 404, "Không tìm thấy biểu mẫu.")
    path = f"/api/forms/{form_of(session, 'sv04').id}/files/completed"
    refused(client_as("gv01").get(path), 404, "Không tìm thấy tệp.")


def test_students_have_no_waiting_list(client_as):
    assert client_as("sv01").get("/api/forms/waiting").status_code == 403


def test_outline_passes_to_the_department(client_as, ink):
    item = outline_waiting(client_as("gv02"))
    form = confirm(client_as("gv02"), item["id"], ink).json()
    assert (form["status"], [file["key"] for file in form["files"]]) == (
        "Chờ Bộ môn",
        ["docx", "pdf"],
    )
    assert item["id"] in [other["id"] for other in waiting_of(client_as("bm02"))]


def test_agreed_minutes_move_the_student_to_round_one(client_as, session, ink):
    [item] = waiting_of(client_as("bm02"))
    minutes = session.get(OutlineMinutes, item["id"])
    assert (item["name"], minutes.enrollment.round_id) == ("Biên bản thông qua đề cương", None)
    assert confirm(client_as("bm02"), item["id"], ink).json()["status"] == "Hoàn thành"
    assert minutes.enrollment.round.number == 1
    email = session.scalars(select(Email)).one()
    assert (email.recipient.email, email.subject) == (
        "sv11@fit.test",
        "Kết luận của hội đồng thông qua đề cương",
    )
    assert "Hội đồng kết luận: Thông qua đề cương." in email.body


def test_returned_minutes_are_told_to_the_secretary(client_as, session, ink):
    [item] = waiting_of(client_as("bm02"))
    confirm(client_as("bm02"), item["id"], ink, agree=False, comment="Thiếu ý kiến phản biện.")
    minutes = session.get(OutlineMinutes, item["id"])
    assert (minutes.status, minutes.enrollment.round_id) == ("Không đồng ý", None)
    email = session.scalars(select(Email)).one()
    assert (email.recipient.email, email.subject) == (
        "gv03@fit.test",
        "Biên bản thông qua đề cương: không được đồng ý",
    )


def test_minutes_are_seen_by_the_council_and_supervisors(client_as):
    [item] = waiting_of(client_as("bm02"))
    seen = {
        account: client_as(account).get(f"/api/forms/{item['id']}").status_code
        for account in ("gv03", "gv06", "gv02", "quantri", "gv01", "sv11")
    }
    assert seen == {
        "gv03": 200,
        "gv06": 200,
        "gv02": 200,
        "quantri": 200,
        "gv01": 403,
        "sv11": 403,
    }


def test_two_deans_confirming_at_once(race, ink):
    with race.sessions.begin() as session:
        form_id = form_of(session, "sv06").id
        dean = session.scalars(select(Role).where(Role.name == RoleName.DEAN)).one()
        session.scalars(select(User).where(User.email == "thukykhoa@fit.test")).one().roles = [dean]
    clients = [race.sign_in("bcnkhoa"), race.sign_in("thukykhoa")]
    replies = race.collide(
        f"SELECT 1 FROM forms WHERE id = {form_id} FOR UPDATE",
        *(lambda c=client: confirm(c, form_id, ink) for client in clients),
    )
    assert sorted(reply.status_code for reply in replies) == [200, 409]
    with race.sessions() as session:
        query = select(Approval).where(Approval.form_id == form_id, Approval.level == 3)
        assert len(session.scalars(query).all()) == 1
