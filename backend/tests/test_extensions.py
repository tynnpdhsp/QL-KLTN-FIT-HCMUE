import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from sqlalchemy import select, text

from app.business.extension import ExtensionRequest
from app.business.log import Email
from app.business.status import DeadlineName
from app.business.thesis import Thesis
from app.data.period import DeadlineDB, PeriodDB
from tests.test_changes import pass_all, words
from tests.test_forms import confirm, states, waiting_of
from tests.test_progress import enrollment_of
from tests.test_topics import refused
from tests.test_withdrawals import withdraw

MINE = "/api/extensions/mine"
REASON = "Em cần thêm thời gian thử nghiệm với người dùng."
OUTLINE_FIRST = "Bạn lập đơn gia hạn sau khi đề cương được hội đồng thông qua."
MOVED = "Bạn đã ở đợt báo cáo 2 nên không lập đơn gia hạn được nữa."
LATE = "Đã qua hạn nộp đơn gia hạn."


def ask(client, ink, reason=REASON):
    client.put(MINE, json={"reason": reason})
    return client.post(f"{MINE}/submit", json={"signature": ink})


def deadline_of(session, name=DeadlineName.EXTENSION, number=1):
    period = PeriodDB(session).current()
    return DeadlineDB(session).read_one(period, name, period.rounds[number - 1])


def set_term(client, session, months, until):
    path = f"/api/periods/{PeriodDB(session).current().id}/extension"
    reply = client.put(path, json={"months": months, "until": until})
    assert reply.status_code == 200, reply.text


def task_of(client):
    return client.get("/api/home").json()["task"]


def test_blank_form_carries_the_term_of_the_period(client_as, session):
    state, period = client_as("sv12").get(MINE).json(), PeriodDB(session).current()
    form = state["form"]
    assert (state["refusal"], form["id"], form["kind"], form["code"]) == (
        None,
        None,
        "extension_request",
        "Mẫu 1.2",
    )
    assert (form["content"]["months"], form["content"]["until"]) == (
        3,
        period.extension_until.isoformat(),
    )
    due_at = deadline_of(session).due_at.isoformat()
    assert form["content"]["deadline"] == {"due_at": due_at, "locked": False}
    student = {key: form["student"][key] for key in ("course", "class_name", "program")}
    assert student == {"course": "49", "class_name": "49.01.CNTTA", "program": "Chính quy"}
    query = select(ExtensionRequest).where(
        ExtensionRequest.enrollment_id == enrollment_of(session, "sv12").id
    )
    assert session.scalars(query).all() == []


@pytest.mark.parametrize("account", ["sv01", "sv08", "sv10", "sv24", "sv26", "sv27"])
def test_outline_must_pass_first(client_as, ink, account):
    student = client_as(account)
    assert student.get(MINE).json() == {"form": None, "refusal": OUTLINE_FIRST}
    refused(student.put(MINE, json={"reason": REASON}), 409, OUTLINE_FIRST)
    refused(student.post(f"{MINE}/submit", json={"signature": ink}), 409, OUTLINE_FIRST)


def test_second_round_is_not_extended(client_as, ink):
    student = client_as("sv18")
    form = student.get(MINE).json()["form"]
    assert (form["status"], form["content"]["reason"]) == (
        "Hoàn thành",
        "Thiết bị đo giao trễ nên em chưa đủ số liệu để đánh giá kết quả.",
    )
    refused(student.put(MINE, json={"reason": REASON}), 409, MOVED)
    refused(student.post(f"{MINE}/submit", json={"signature": ink}), 409, MOVED)


def test_admin_sets_the_term_first(client_as, session, ink):
    period = PeriodDB(session).current()
    period.extension_months = period.extension_until = None
    session.flush()
    message, student = (
        "Khoa chưa đặt thời gian gia hạn nên bạn chưa lập được đơn.",
        client_as("sv12"),
    )
    assert student.get(MINE).json() == {"form": None, "refusal": message}
    refused(ask(student, ink), 409, message)
    set_term(client_as("quantri"), session, 2, "2027-08-31")
    assert ask(student, ink).json()["content"]["until"] == "2027-08-31"


def test_reason_and_signature_are_needed(client_as, ink):
    student = client_as("sv12")
    refused(ask(student, ink, "  "), 422, "Hãy nhập lý do gia hạn.")
    refused(ask(student, None), 422, "Hãy ký trước khi gửi.")
    form = student.get(MINE).json()["form"]
    assert (form["status"], form["content"]["reason"]) == ("Nháp", REASON)


def test_request_goes_to_the_supervisors_then_the_dean(client_as, session, ink):
    form = ask(client_as("sv17"), ink).json()
    assert [level["name"] for level in form["levels"]] == ["GVHD chính", "GVHD phụ", "BCN Khoa"]
    [email] = session.scalars(select(Email)).all()
    assert (email.recipient.email, email.subject) == (
        "gv01@fit.test",
        "Biểu mẫu chờ xác nhận: Đơn gia hạn của Tạ Thanh Tâm",
    )
    assert states(confirm(client_as("gv01"), form["id"], ink).json()) == [
        "agreed",
        "waiting",
        "next",
    ]
    assert states(confirm(client_as("gv05"), form["id"], ink).json())[-1] == "waiting"
    assert form["id"] in [item["id"] for item in waiting_of(client_as("bcnkhoa"))]
    assert confirm(client_as("bm01"), form["id"], ink).status_code == 409


def test_agreed_request_moves_the_student_to_round_two(client_as, session, ink, sample_file):
    student, enrollment = client_as("sv12"), enrollment_of(session, "sv12")
    form = ask(student, ink).json()
    pass_all(client_as, form["id"], ink, "gv01")
    assert enrollment_of(session, "sv12").round.number == 1
    pass_all(client_as, form["id"], ink, "bcnkhoa")
    session.refresh(enrollment)
    assert enrollment.round.number == 2

    last = session.scalars(select(Email).order_by(Email.id.desc())).first()
    due_at = deadline_of(session, DeadlineName.THESIS, 2).due_at
    assert (last.recipient.email, last.subject) == (
        "sv12@fit.test",
        "Đơn gia hạn: BCN Khoa đồng ý",
    )
    assert f"đợt báo cáo 2. Hạn nộp khóa luận là {due_at:%H:%M %d/%m/%Y}." in last.body

    files = {"docx": sample_file("khoa_luan.docx"), "pdf": sample_file("khoa_luan.pdf")}
    state = student.post("/api/theses/mine", files=files).json()
    assert (state["round"], state["thesis"] is not None, state["earlier"]) == (2, True, [])
    refused(student.put(MINE, json={"reason": REASON}), 409, MOVED)


def test_thesis_of_round_one_stays(client_as, session, ink):
    student = client_as("sv29")
    before = student.get("/api/theses/mine").json()["thesis"]
    form_id = student.get(MINE).json()["form"]["id"]
    pass_all(client_as, form_id, ink, "gv04", "bcnkhoa")
    state = student.get("/api/theses/mine").json()
    assert (state["round"], state["thesis"], state["earlier"]) == (2, None, [before])
    assert before["scan"] == {"percent": 41, "result": "Chưa đạt"}
    first = PeriodDB(session).current().rounds[0]
    rows = client_as("quantri").get("/api/theses", params={"round_id": first.id}).json()
    assert [row["outdated"] for row in rows if row["id"] == before["id"]] == [True]


def test_unscanned_thesis_of_round_one_leaves_the_queue(client_as, session, ink, sample_file):
    admin, student = client_as("quantri"), client_as("sv13")
    thesis_id = student.get("/api/theses/mine").json()["thesis"]["id"]
    first = PeriodDB(session).current().rounds[0].id

    def queue():
        rows = admin.get("/api/theses", params={"round_id": first}).json()
        waiting = admin.get("/api/auth/me").json()["waiting"].get("/scans", 0)
        return thesis_id in [row["id"] for row in rows], waiting

    listed, waiting = queue()
    assert listed is True
    pass_all(client_as, ask(student, ink).json()["id"], ink, "gv02", "bcnkhoa")
    assert queue() == (False, waiting - 1)
    refused(
        admin.post(
            f"/api/theses/{thesis_id}/scan",
            data={"percent": "12"},
            files={"file": sample_file("ket_qua_quet.pdf")},
        ),
        409,
        "SV đã chuyển sang đợt báo cáo 2 nên không quét bản của đợt 1 nữa.",
    )
    assert [item["id"] for item in student.get("/api/theses/mine").json()["earlier"]] == [thesis_id]


def test_refused_request_keeps_the_round(client_as, session, ink):
    student = client_as("sv12")
    form = ask(student, ink).json()
    confirm(client_as("gv01"), form["id"], ink)
    confirm(client_as("bcnkhoa"), form["id"], ink, agree=False, comment="Em nộp ở đợt này.")
    assert enrollment_of(session, "sv12").round.number == 1
    again = ask(student, ink, "Em bị ốm, có giấy ra viện.").json()
    assert (again["id"], again["status"]) == (form["id"], "Chờ GVHD chính")
    assert again["content"]["reason"] == "Em bị ốm, có giấy ra viện."


def test_printed_request_follows_the_form_of_the_faculty(client_as, session, ink):
    set_term(client_as("quantri"), session, 3, "2027-06-30")
    student = client_as("sv12")
    form = ask(student, ink, "Lý do thứ nhất.\nLý do thứ hai.").json()
    done = pass_all(client_as, form["id"], ink, "gv01", "bcnkhoa")
    assert done["files"] == [{"key": "completed", "name": "Mau_1_2_49.01.104.912.docx"}]
    document, body, cells = words(student, form["id"])
    assert "thêm 03 tháng đến hết ngày 30 tháng 06 năm 2027" in body
    assert "GVHD: Trần Quốc Bảo" in body and "Hiện là sinh viên khoá 49" in body
    assert "Lớp 49.01.CNTTA" in body and "Hệ Đào tạo Chính quy" in body
    assert "Lý do thứ nhất." in body.splitlines() and "Lý do thứ hai." in body.splitlines()
    assert "Phân loại tài liệu tiếng Việt theo chủ đề" in body.splitlines()
    assert "{{" not in body and "{%" not in body and "None" not in body
    assert "Trần Quốc Bảo" in cells[0] and "Mai Thảo Nguyên" in cells[1]
    assert "Phạm Thị Thu Hà" in cells[2]
    assert cells[3].split("\n")[:2] == ["Ý kiến của Phòng Đào tạo", "(kí tên, ghi rõ họ và tên)"]
    assert cells[3].split("\n")[2:] in ([], [""])
    assert len(document.inline_shapes) == 3


def test_sent_request_keeps_the_term_of_that_moment(client_as, session, ink):
    admin, student, lecturer = client_as("quantri"), client_as("sv12"), client_as("gv01")
    student.put(MINE, json={"reason": REASON})
    set_term(admin, session, 2, "2027-05-31")
    assert student.get(MINE).json()["form"]["content"]["months"] == 2
    form = student.post(f"{MINE}/submit", json={"signature": ink}).json()
    set_term(admin, session, 4, "2027-07-31")
    path = f"/api/forms/{form['id']}"
    for client in (student, lecturer):
        content = client.get(path).json()["content"]
        assert (content["months"], content["until"]) == (2, "2027-05-31")

    confirm(lecturer, form["id"], ink, agree=False, comment="Ghi rõ lý do.")
    assert lecturer.get(path).json()["content"]["months"] == 2
    assert student.get(MINE).json()["form"]["content"]["months"] == 4
    assert ask(student, ink).json()["content"]["until"] == "2027-07-31"


def test_sending_stops_at_the_deadline(client_as, session, ink, at):
    due_at, student = deadline_of(session).due_at, client_as("sv12")
    student.put(MINE, json={"reason": REASON})
    at((due_at + timedelta(seconds=1)).isoformat())
    refused(student.post(f"{MINE}/submit", json={"signature": ink}), 409, LATE)
    assert student.get(MINE).json()["form"]["content"]["deadline"]["locked"] is True
    at(due_at.isoformat())
    assert student.post(f"{MINE}/submit", json={"signature": ink}).status_code == 200


def test_admin_reopens_the_deadline(client_as, session, ink, at):
    deadline, student = deadline_of(session), client_as("sv12")
    at((deadline.due_at + timedelta(days=1)).isoformat())
    refused(ask(student, ink), 409, LATE)
    path = f"/api/periods/{deadline.period_id}/deadlines/{deadline.id}"
    due = (deadline.due_at + timedelta(days=5)).isoformat()
    client_as("quantri").put(path, json={"due_at": due})
    assert ask(student, ink).status_code == 200


def test_request_is_withdrawn_within_the_deadline(client_as, session, at):
    student, due_at = client_as("sv29"), deadline_of(session).due_at
    form = student.get(MINE).json()["form"]
    assert form["can_withdraw"] is True
    at((due_at + timedelta(seconds=1)).isoformat())
    message = "Đã qua hạn nộp đơn gia hạn nên không rút được."
    refused(withdraw(student, form["id"]), 409, message)
    at(due_at.isoformat())
    assert withdraw(student, form["id"]).json()["status"] == "Nháp"


def test_supervisor_answers_after_the_deadline(client_as, session, ink, at):
    form_id = client_as("sv29").get(MINE).json()["form"]["id"]
    at((deadline_of(session).due_at + timedelta(days=2)).isoformat())
    pass_all(client_as, form_id, ink, "gv04", "bcnkhoa")
    assert enrollment_of(session, "sv29").round.number == 2


@pytest.mark.parametrize(
    ("account", "status"),
    [
        ("gv04", 200),
        ("bm04", 200),
        ("bcnkhoa", 200),
        ("quantri", 200),
        ("gv01", 403),
        ("sv12", 403),
    ],
)
def test_who_sees_a_request(client_as, account, status):
    form_id = client_as("sv29").get(MINE).json()["form"]["id"]
    assert client_as(account).get(f"/api/forms/{form_id}").status_code == status


def test_home_tells_where_the_request_is(client_as, session, ink):
    student = client_as("sv12")
    assert task_of(student)["title"] == "Nộp khóa luận"
    form_id = ask(student, ink).json()["id"]
    assert (task_of(student)["title"], task_of(student)["path"]) == (
        "Đơn gia hạn đang chờ GVHD chính",
        "/extension",
    )
    confirm(client_as("gv01"), form_id, ink)
    assert task_of(student)["title"] == "Đơn gia hạn đang chờ BCN Khoa"
    confirm(client_as("bcnkhoa"), form_id, ink)
    due_at = deadline_of(session, DeadlineName.THESIS, 2).due_at.isoformat()
    assert (task_of(student)["title"], task_of(student)["due_at"]) == ("Nộp khóa luận", due_at)


@pytest.mark.parametrize("account", ["sv12", "sv14"])
def test_home_suggests_an_extension_when_the_thesis_is_late(client_as, session, at, account):
    thesis, extension = deadline_of(session, DeadlineName.THESIS), deadline_of(session)
    extension.due_at = thesis.due_at + timedelta(days=7)
    session.flush()
    at((thesis.due_at + timedelta(days=1)).isoformat())
    task = task_of(client_as(account))
    assert (task["title"], task["path"], task["due_at"]) == (
        "Lập đơn gia hạn",
        "/extension",
        extension.due_at.isoformat(),
    )
    at((extension.due_at + timedelta(days=1)).isoformat())
    task = task_of(client_as(account))
    assert (task["title"], task["path"]) == ("Đã qua hạn nộp khóa luận", "/thesis")


def test_submitted_thesis_is_not_asked_to_extend(client_as, session, at):
    thesis, extension = deadline_of(session, DeadlineName.THESIS), deadline_of(session)
    extension.due_at = thesis.due_at + timedelta(days=7)
    session.flush()
    at((thesis.due_at + timedelta(days=1)).isoformat())
    assert task_of(client_as("sv13"))["title"] == "Khóa luận chờ quét trùng lặp"
    assert task_of(client_as("sv15"))["title"] == "Chờ kết quả bảo vệ"


def test_only_students_ask(client_as):
    assert client_as("gv01").get(MINE).status_code == 403
    refused(client_as("cu01").get(MINE), 409, "Bạn chưa có trong đợt khóa luận này.")


def test_first_draft_saved_twice_at_once(race):
    with race.sessions.begin() as session:
        enrollment_id = enrollment_of(session, "sv12").id
    client = race.sign_in("sv12")
    replies = race.collide(
        f"SELECT 1 FROM enrollments WHERE id = {enrollment_id} FOR UPDATE",
        *(lambda r=reason: client.put(MINE, json={"reason": r}) for reason in ("Một", "Hai")),
    )
    assert [reply.status_code for reply in replies] == [200, 200]
    with race.sessions() as session:
        query = select(ExtensionRequest).where(ExtensionRequest.enrollment_id == enrollment_id)
        assert len(session.scalars(query).all()) == 1


def test_thesis_sent_while_the_round_changes(race, sample_file, at):
    with race.sessions.begin() as session:
        enrollment = enrollment_of(session, "sv12")
        enrollment_id, second = enrollment.id, enrollment.period.rounds[1].id
        first_due_at = deadline_of(session, DeadlineName.THESIS).due_at
    at((first_due_at + timedelta(days=1)).isoformat())
    client = race.sign_in("sv12")
    files = {"docx": sample_file("khoa_luan.docx"), "pdf": sample_file("khoa_luan.pdf")}
    move = text("UPDATE enrollments SET round_id = :round WHERE id = :id")
    with race.engine.connect() as dean, ThreadPoolExecutor() as pool:
        dean.execute(move, {"round": second, "id": enrollment_id})
        reply = pool.submit(client.post, "/api/theses/mine", files=files)
        deadline = time.monotonic() + 10
        while race.count_blocked() < 1 and time.monotonic() < deadline:
            time.sleep(0.02)
        dean.commit()
        assert reply.result(timeout=10).json()["round"] == 2
    with race.sessions() as session:
        query = select(Thesis.round_id).where(Thesis.enrollment_id == enrollment_id)
        assert session.scalars(query).all() == [second]
