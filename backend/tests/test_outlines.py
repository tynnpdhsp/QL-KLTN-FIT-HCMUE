from datetime import timedelta
from io import BytesIO

import pytest
from docx import Document
from sqlalchemy import func, select

from app.business.log import ActivityLog, Email
from app.business.outline import OutlineMinutes, PlannedTask
from app.business.status import DeadlineName, SupervisorRole
from app.business.supervisor import Supervisor
from app.data.form import FormDB
from app.data.period import DeadlineDB, EnrollmentDB, PeriodDB
from app.data.user import UserDB
from tests.test_forms import confirm, outline_waiting, states, waiting_of
from tests.test_topics import refused

MINE = "/api/outlines/mine"
SENT = "Biểu mẫu này đã được gửi."
CHANGES = "Thông qua đề cương nhưng sinh viên phải chỉnh sửa theo góp ý"
PLAN = {
    "weeks": 15,
    "tasks": [
        {"week": "1 – 5", "task": "Khảo sát & phân tích <yêu cầu>", "note": None},
        {"week": "6 – 15", "task": "Cài đặt, thử nghiệm", "note": "Báo cáo mỗi tuần"},
    ],
}
RECORD = {
    "progress": "Sinh viên trình bày trong 10 phút.\nHội đồng đặt ba câu hỏi.",
    "title_opinion": "Giữ nguyên tên đề tài.",
    "content_opinion": "Nội dung phù hợp.",
    "conclusion": "Thông qua đề cương",
    "allow_resubmit": None,
}


def outline_of(session, account):
    student = UserDB(session).read_by_email(f"{account}@fit.test")
    enrollment = EnrollmentDB(session).read_of(PeriodDB(session).current(), student)
    return FormDB(session).find_outline(enrollment)


def attach(client, *files):
    return client.put(f"{MINE}/files", files={name.split(".")[-1]: (name, x) for name, x in files})


def fill(client, sample_file, plan=PLAN):
    attach(client, sample_file("de_cuong.docx"), sample_file("de_cuong.pdf"))
    return client.put(MINE, json=plan)


def send(client, ink):
    return client.post(f"{MINE}/submit", json={"signature": ink})


def minutes_path(session, account="sv10"):
    return f"/api/outlines/{outline_of(session, account).id}/minutes"


def words(data):
    document = Document(BytesIO(data))
    cells = [cell.text for table in document.tables for row in table.rows for cell in row.cells]
    text = "\n".join([paragraph.text for paragraph in document.paragraphs] + cells)
    assert "{{" not in text and "{%" not in text and "None" not in text
    return document, text


def test_blank_outline_is_not_saved_by_opening(client_as, session):
    form = client_as("sv08").get(MINE).json()
    assert (form["id"], form["kind"], form["code"], form["status"]) == (
        None,
        "outline",
        "Mẫu 2.1",
        "Nháp",
    )
    assert (form["student"]["name"], form["supervisors"][0]["name"]) == (
        "Bùi Khánh Huyền",
        "Trần Quốc Bảo",
    )
    assert states(form) == ["next"] * 3
    assert outline_of(session, "sv08") is None


def test_draft_may_be_incomplete_and_is_replaced(client_as, session):
    student = client_as("sv08")
    draft = {"weeks": None, "tasks": [{"week": "1", "task": ""}, {"week": " ", "task": ""}]}
    form = student.put(MINE, json=draft).json()
    assert (form["status"], form["content"]["weeks"]) == ("Nháp", None)
    assert form["content"]["tasks"] == [{"week": "1", "task": "", "note": None}]

    form = student.put(MINE, json=PLAN).json()
    assert form["content"]["tasks"] == PLAN["tasks"]
    assert student.get(MINE).json()["content"]["tasks"] == PLAN["tasks"]
    query = select(func.count()).where(PlannedTask.outline_id == form["id"])
    assert session.scalar(query) == 2
    assert client_as("gv01").get(f"/api/forms/{form['id']}").status_code == 403


def test_sending_needs_every_part(client_as, sample_file, ink):
    student = client_as("sv08")
    files = "Hãy tải lên đủ tệp .docx và tệp .pdf."
    refused(send(student, ink), 422, files)
    attach(student, sample_file("de_cuong.docx"))
    refused(send(student, ink), 422, files)
    form = attach(student, sample_file("de_cuong.pdf")).json()
    assert (form["content"]["docx"], form["content"]["pdf"]) == (True, True)
    refused(send(student, ink), 422, "Hãy nhập số tuần thực hiện.")
    student.put(MINE, json={"weeks": 15, "tasks": []})
    refused(send(student, ink), 422, "Hãy nhập ít nhất một công việc dự kiến.")
    student.put(MINE, json={"weeks": 15, "tasks": [{"week": "1", "task": ""}]})
    refused(send(student, ink), 422, "Hãy nhập đủ tuần và công việc ở mỗi dòng.")
    student.put(MINE, json=PLAN)
    refused(send(student, None), 422, "Hãy ký trước khi gửi.")
    assert send(student, ink).json()["status"] == "Chờ GVHD chính"


def test_outline_goes_to_the_main_supervisor(client_as, session, sample_file, ink):
    student = client_as("sv08")
    fill(student, sample_file)
    form = send(student, ink).json()
    assert states(form) == ["waiting", "next", "next"]
    email = session.scalars(select(Email)).one()
    assert (email.recipient.email, email.subject) == (
        "gv01@fit.test",
        "Biểu mẫu chờ xác nhận: Đề cương của Bùi Khánh Huyền",
    )
    log = session.scalars(select(ActivityLog)).one()
    assert (log.action, log.content) == ("Ký biểu mẫu", "Mẫu 2.1. Đề cương của Bùi Khánh Huyền")
    refused(student.put(MINE, json=PLAN), 409, SENT)
    refused(attach(student, sample_file("de_cuong.pdf")), 409, SENT)
    refused(send(student, ink), 409, SENT)


@pytest.mark.parametrize("weeks", [0, -1, 53, 100_000])
def test_weeks_are_within_a_year(client_as, weeks):
    reply = client_as("sv08").put(MINE, json={"weeks": weeks, "tasks": []})
    refused(reply, 422, "Số tuần thực hiện phải từ 1 đến 52.")


def test_wrong_file_keeps_the_old_one(client_as, session, sample_file):
    student = client_as("sv08")
    attach(student, sample_file("de_cuong.docx"))
    old = outline_of(session, "sv08").docx
    wrong = ("de_cuong.docx", sample_file("de_cuong.pdf")[1])
    refused(attach(student, wrong), 422, "Tệp không đúng định dạng .docx.")
    big = ("de_cuong.pdf", b"%PDF-" + b"0" * (20 * 1024 * 1024))
    refused(attach(student, big), 422, "Tệp lớn hơn giới hạn 20 MB của đợt.")
    assert (outline_of(session, "sv08").docx, outline_of(session, "sv08").pdf) == (old, None)


@pytest.mark.parametrize("account", ["sv01", "sv03", "sv04", "sv06"])
def test_outline_waits_for_the_registration(client_as, sample_file, ink, account):
    student = client_as(account)
    assert student.get(MINE).json() is None
    message = "Bạn nộp đề cương sau khi phiếu đăng ký được BCN Khoa đồng ý."
    refused(student.put(MINE, json=PLAN), 409, message)
    refused(attach(student, sample_file("de_cuong.pdf")), 409, message)
    refused(send(student, ink), 409, message)


def test_sending_stops_at_the_deadline(client_as, session, sample_file, ink, at):
    period = PeriodDB(session).current()
    due_at = DeadlineDB(session).read_one(period, DeadlineName.OUTLINE).due_at
    student = client_as("sv08")
    fill(student, sample_file)
    at((due_at + timedelta(seconds=1)).isoformat())
    refused(send(student, ink), 409, "Đã qua hạn nộp đề cương.")
    assert student.get(MINE).json()["content"]["deadline"]["locked"] is True
    at(due_at.isoformat())
    assert send(student, ink).status_code == 200


def test_returned_outline_is_changed_and_sent_again(client_as, session, ink):
    item = outline_waiting(client_as("gv02"))
    confirm(client_as("gv02"), item["id"], ink, agree=False, comment="Kế hoạch còn sơ sài.")
    student = client_as("sv09")
    form = student.put(MINE, json=PLAN).json()
    assert (form["status"], states(form)[0]) == ("Không đồng ý", "rejected")
    assert (send(student, ink).json()["status"]) == "Chờ GVHD chính"
    supervisors = select(Supervisor).where(
        Supervisor.enrollment_id == outline_of(session, "sv09").enrollment_id
    )
    assert len(session.scalars(supervisors).all()) == 1


def test_two_supervisors_and_the_printed_outline(client_as, session, sample_file, ink):
    student, second = client_as("sv08"), UserDB(session).read_by_email("gv05@fit.test")
    account = UserDB(session).read_by_email("sv08@fit.test")
    enrollment = EnrollmentDB(session).read_of(PeriodDB(session).current(), account)
    role = SupervisorRole.SECOND
    session.add(Supervisor(role=role, enrollment_id=enrollment.id, lecturer_id=second.id))
    session.flush()
    fill(student, sample_file)
    form = send(student, ink).json()
    assert [level["name"] for level in form["levels"]] == [
        "GVHD chính",
        "GVHD phụ",
        "Bộ môn",
        "BCN Khoa",
    ]
    for approver in ("gv01", "gv05", "bm01", "bcnkhoa"):
        reply = confirm(client_as(approver), form["id"], ink, comment=f"Ý kiến của {approver}.")
        assert reply.status_code == 200
    assert reply.json()["status"] == "Hoàn thành"
    assert {"key": "completed", "name": "Mau_2_1_49.01.104.908.docx"} in reply.json()["files"]
    data = student.get(f"/api/forms/{form['id']}/files/completed").content
    document, text = words(data)
    for part in (
        "BÙI KHÁNH HUYỀN",
        "trong 15 tuần",
        "Trần Quốc Bảo; Bùi Đức Trí",
        "Ý kiến của gv05.",
    ):
        assert part in text
    rows = [[cell.text for cell in row.cells] for row in document.tables[1].rows]
    assert rows == [
        ["Tuần", "Công việc dự kiến", "Ghi chú"],
        ["1 – 5", "Khảo sát & phân tích <yêu cầu>", ""],
        ["6 – 15", "Cài đặt, thử nghiệm", "Báo cáo mỗi tuần"],
    ]
    assert len(document.inline_shapes) == 5


def test_secretary_sees_only_assigned_outlines(client_as, session):
    rows = client_as("gv03").get("/api/outlines/assigned").json()
    assert [(row["student"], row["minutes"]) for row in rows] == [
        ("Đỗ Phương Linh", None),
        ("Lý Thành Long", "Chờ Chủ tịch hội đồng"),
    ]
    assert rows[0]["place"] == "Phòng A101"
    assert client_as("gv06").get("/api/outlines/assigned").json() == []


def test_blank_minutes_carry_the_meeting(client_as, session):
    form = client_as("gv03").get(minutes_path(session)).json()
    assert (form["id"], form["code"], form["student"]["name"]) == (
        None,
        "Mẫu 2.3",
        "Đỗ Phương Linh",
    )
    assert form["content"]["outline_id"] == outline_of(session, "sv10").id
    assert form["content"]["members"] == [
        {"name": "Phan Văn Lộc", "duty": "Chủ tịch"},
        {"name": "Võ Thành Đạt", "duty": "Thư ký"},
        {"name": "Hoàng Kim Yến", "duty": "Ủy viên"},
    ]
    outline_id = outline_of(session, "sv10").id
    query = select(func.count(OutlineMinutes.id)).where(OutlineMinutes.outline_id == outline_id)
    assert session.scalar(query) == 0


@pytest.mark.parametrize("account", ["gv06", "bm02", "gv01", "gv05", "sv10", "quantri"])
def test_only_the_secretary_writes_minutes(client_as, session, ink, account):
    client, path = client_as(account), minutes_path(session)
    assert client.get(path).status_code == 403
    assert client.put(path, json=RECORD).status_code == 403
    assert client.post(f"{path}/submit", json={"signature": ink}).status_code == 403


def test_missing_outline(client_as, session):
    minutes = session.scalars(select(OutlineMinutes)).first()
    for number in (999999, minutes.id):
        reply = client_as("gv03").get(f"/api/outlines/{number}/minutes")
        refused(reply, 404, "Không tìm thấy đề cương.")


def test_minutes_need_every_part(client_as, session, ink):
    secretary, path = client_as("gv03"), minutes_path(session)
    message = "Hãy nhập đủ các mục của biên bản."
    refused(secretary.post(f"{path}/submit", json={"signature": ink}), 422, message)
    for part in ("progress", "title_opinion", "content_opinion"):
        assert secretary.put(path, json={**RECORD, part: "  "}).status_code == 200
        refused(secretary.post(f"{path}/submit", json={"signature": ink}), 422, message)
    secretary.put(path, json={**RECORD, "conclusion": None})
    refused(secretary.post(f"{path}/submit", json={"signature": ink}), 422, message)
    form = secretary.put(path, json={**RECORD, "conclusion": "Không thông qua đề cương"}).json()
    message = "Hãy chọn có cho SV nộp lại đề cương hay không."
    refused(secretary.post(f"{path}/submit", json={"signature": ink}), 422, message)
    secretary.put(path, json=RECORD)
    refused(secretary.post(f"{path}/submit", json={}), 422, "Hãy ký trước khi gửi.")
    assert client_as("bm02").get(f"/api/forms/{form['id']}").status_code == 403
    assert secretary.put(path, json={**RECORD, "conclusion": "Khác"}).status_code == 422


def test_resubmitting_is_asked_only_when_failed(client_as, session):
    form = client_as("gv03").put(minutes_path(session), json={**RECORD, "allow_resubmit": True})
    assert form.json()["content"]["allow_resubmit"] is None


@pytest.mark.parametrize("conclusion", ["Thông qua đề cương", CHANGES])
def test_agreed_minutes_open_round_one(client_as, session, ink, conclusion):
    secretary, path = client_as("gv03"), minutes_path(session)
    secretary.put(path, json={**RECORD, "conclusion": conclusion})
    form = secretary.post(f"{path}/submit", json={"signature": ink}).json()
    assert form["status"] == "Chờ Chủ tịch hội đồng"
    refused(secretary.put(path, json=RECORD), 409, SENT)
    outline = outline_of(session, "sv10")
    assert outline.enrollment.round is None
    assert client_as("sv10").get(MINE).json()["content"]["conclusion"] is None

    done = confirm(client_as("bm02"), form["id"], ink).json()
    assert done["status"] == "Hoàn thành"
    assert outline.enrollment.round.number == 1
    assert client_as("sv10").get(MINE).json()["content"]["conclusion"] == conclusion
    emails = session.scalars(select(Email).order_by(Email.id)).all()
    assert [email.recipient.email for email in emails] == ["bm02@fit.test", "sv10@fit.test"]
    assert f"Hội đồng kết luận: {conclusion}." in emails[1].body

    document, text = words(secretary.get(f"/api/forms/{form['id']}/files/completed").content)
    for part in ("Phan Văn Lộc", "Võ Thành Đạt", "Hoàng Kim Yến", "08:00, ngày", "Phòng A101"):
        assert part in text
    assert {"Sinh viên trình bày trong 10 phút.", "Hội đồng đặt ba câu hỏi."} <= {
        paragraph.text for paragraph in document.paragraphs
    }
    ticked = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if 'w:char="F0FE"' in paragraph._p.xml
    ]
    assert (ticked, len(document.inline_shapes)) == ([conclusion], 2)


@pytest.mark.parametrize(("allowed", "words_"), [(True, "cho"), (False, "không cho")])
def test_failed_outline_stays_out_of_the_round(client_as, session, ink, allowed, words_):
    secretary, path = client_as("gv03"), minutes_path(session)
    failed = {"conclusion": "Không thông qua đề cương", "allow_resubmit": allowed}
    secretary.put(path, json={**RECORD, **failed})
    form = secretary.post(f"{path}/submit", json={"signature": ink}).json()
    confirm(client_as("bm02"), form["id"], ink)
    assert outline_of(session, "sv10").enrollment.round is None
    email = session.scalars(select(Email).order_by(Email.id.desc())).first()
    assert f"Hội đồng {words_} bạn sửa và nộp lại đề cương." in email.body


def test_returned_minutes_are_written_again(client_as, session, ink):
    [item] = waiting_of(client_as("bm02"))
    confirm(client_as("bm02"), item["id"], ink, agree=False, comment="Thiếu câu hỏi.")
    secretary, path = client_as("gv03"), minutes_path(session, "sv11")
    form = secretary.put(path, json=RECORD).json()
    assert (form["id"], form["status"]) == (item["id"], "Không đồng ý")
    again = secretary.post(f"{path}/submit", json={"signature": ink}).json()
    assert (again["status"], states(again)) == ("Chờ Chủ tịch hội đồng", ["waiting"])


def test_minutes_of_an_ended_period_are_read_only(client_as, session, ink, at):
    secretary, path = client_as("gv03"), minutes_path(session)
    at((PeriodDB(session).current().last_deadline().due_at + timedelta(seconds=1)).isoformat())
    message = "Đợt khóa luận đã kết thúc nên không sửa được."
    refused(secretary.put(path, json=RECORD), 409, message)
    refused(secretary.post(f"{path}/submit", json={"signature": ink}), 409, message)
    assert secretary.get(path).status_code == 200


def test_first_two_files_arriving_together(race, sample_file):
    student = race.sign_in("sv08")
    replies = race.collide(
        "LOCK TABLE outlines IN SHARE MODE",
        lambda: attach(student, sample_file("de_cuong.docx")),
        lambda: attach(student, sample_file("de_cuong.pdf")),
    )
    assert [reply.status_code for reply in replies] == [200, 200]
    with race.sessions() as session:
        outline = outline_of(session, "sv08")
        assert outline.docx and outline.pdf


def test_minutes_saved_twice_at_once_stay_single(race):
    with race.sessions() as session:
        path, outline_id = minutes_path(session), outline_of(session, "sv10").id
    secretary = race.sign_in("gv03")
    lock = f"SELECT 1 FROM forms WHERE id = {outline_id} FOR UPDATE"
    save = lambda: secretary.put(path, json=RECORD)  # noqa: E731
    assert [reply.status_code for reply in race.collide(lock, save, save)] == [200, 200]
    with race.sessions() as session:
        query = select(func.count(OutlineMinutes.id))
        assert session.scalar(query.where(OutlineMinutes.outline_id == outline_id)) == 1
