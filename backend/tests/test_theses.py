from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.business.log import ActivityLog, Email
from app.business.period import ENDED, Enrollment, Period
from app.business.status import DeadlineName
from app.business.thesis import ScanResult, Thesis
from app.data.period import DeadlineDB, EnrollmentDB, PeriodDB
from app.data.thesis import ThesisDB
from app.data.user import UserDB
from app.infrastructure import storage
from tests.test_topics import refused

MINE = "/api/theses/mine"
BOTH = "Hãy chọn đủ tệp .docx và tệp .pdf."
LATE = "Đã qua hạn nộp khóa luận."
WHOLE = "Tỷ lệ trùng lặp phải là số nguyên từ 0 đến 100."
STALE = "SV vừa nộp lại khóa luận. Hãy tải bản mới rồi quét lại."


@pytest.fixture
def files(sample_file):
    return {"docx": sample_file("khoa_luan.docx"), "pdf": sample_file("khoa_luan.pdf")}


@pytest.fixture
def scan(client_as, sample_file):
    def send(thesis, percent, file="ket_qua_quet.pdf", **more):
        return client_as("quantri").post(
            f"/api/theses/{thesis.id}/scan",
            data={**({} if percent is None else {"percent": percent}), **more},
            files={"file": sample_file(file)} if file else None,
        )

    return send


def enrollment_of(session, account):
    student = UserDB(session).read_by_email(f"{account}@fit.test")
    return EnrollmentDB(session).read_of(PeriodDB(session).current(), student)


def thesis_of(session, account):
    enrollment = enrollment_of(session, account)
    return ThesisDB(session).read_of(enrollment, enrollment.round)


def old_thesis(session):
    query = select(Thesis).join(Thesis.enrollment).join(Enrollment.period)
    return session.scalars(query.where(Period.year == "2025 – 2026")).first()


def due_of(session, number=1):
    period = PeriodDB(session).current()
    round_ = period.rounds[number - 1]
    return DeadlineDB(session).read_one(period, DeadlineName.THESIS, round_).due_at


def listed(client, session, result=None, number=1):
    round_ = PeriodDB(session).current().rounds[number - 1]
    params = {"round_id": round_.id, **({"result": result} if result else {})}
    rows = client.get("/api/theses", params=params).json()
    return [row["student"]["code"][-2:] for row in rows]


def test_student_submits_both_files(client_as, session, files, at):
    client = client_as("sv12")
    before = client.get(MINE).json()
    assert (before["round"], before["max_file_mb"], before["thesis"]) == (1, 20, None)
    assert before["deadline"]["locked"] is False

    at("2026-12-24T09:12")
    reply = client.post(MINE, files=files)
    assert reply.status_code == 200
    thesis = reply.json()["thesis"]
    assert thesis["submitted_at"] == "2026-12-24T09:12:00"
    assert (thesis["scan"], thesis["has_council"]) == (None, False)
    assert client.get(MINE).json() == reply.json()
    assert "12" in listed(client_as("quantri"), session, "Chưa quét")


@pytest.mark.parametrize("missing", [["docx"], ["pdf"], ["docx", "pdf"]])
def test_both_files_are_needed(client_as, files, missing):
    chosen = {name: file for name, file in files.items() if name not in missing}
    refused(client_as("sv12").post(MINE, files=chosen), 422, BOTH)


def test_bad_file_keeps_the_submitted_version(client_as, session, files):
    before = thesis_of(session, "sv14")
    kept = (before.docx, before.pdf, before.submitted_at, before.scan.percent)
    renamed = {**files, "docx": ("khoa_luan.docx", files["pdf"][1])}
    refused(client_as("sv14").post(MINE, files=renamed), 422, "Tệp không đúng định dạng .docx.")
    wrong = {**files, "pdf": files["docx"]}
    refused(client_as("sv14").post(MINE, files=wrong), 422, "Tệp không đúng định dạng .pdf.")
    after = thesis_of(session, "sv14")
    assert (after.docx, after.pdf, after.submitted_at, after.scan.percent) == kept


def test_file_larger_than_the_limit_of_the_period(client_as, session, files):
    PeriodDB(session).current().max_file_mb = 1
    session.flush()
    big = {**files, "pdf": ("khoa_luan.pdf", b"%PDF-" + bytes(storage.MB))}
    message = "Tệp lớn hơn giới hạn 1 MB của đợt."
    refused(client_as("sv12").post(MINE, files=big), 422, message)


def test_deadline_is_checked_when_sending(client_as, session, files, at):
    client, due_at = client_as("sv12"), due_of(session)
    assert client.get(MINE).json()["deadline"]["locked"] is False
    at((due_at + timedelta(seconds=1)).isoformat())
    refused(client.post(MINE, files=files), 409, LATE)
    refused(client_as("sv14").post(MINE, files=files), 409, LATE)
    assert client.get(MINE).json()["deadline"]["locked"] is True

    period = PeriodDB(session).current()
    deadline = DeadlineDB(session).read_one(period, DeadlineName.THESIS, period.rounds[0])
    deadline.due_at = due_at + timedelta(days=1)
    session.flush()
    assert client.post(MINE, files=files).status_code == 200


def test_resubmitting_drops_the_old_scan(client_as, session, files, at):
    old = thesis_of(session, "sv14")
    key = old.docx
    assert old.scan.percent == 35
    at("2026-12-24T09:12")
    thesis = client_as("sv14").post(MINE, files=files).json()["thesis"]
    assert (thesis["id"], thesis["scan"]) == (old.id, None)
    assert thesis["submitted_at"] == "2026-12-24T09:12:00"
    assert thesis_of(session, "sv14").docx != key
    query = select(ScanResult).where(ScanResult.thesis_id == old.id)
    assert session.scalars(query).one_or_none() is None
    assert "14" in listed(client_as("quantri"), session, "Chưa quét")


def test_thesis_with_a_council_cannot_be_resubmitted(client_as, session, files, at):
    message = "Khóa luận đã có hội đồng chấm nên không nộp lại được."
    client = client_as("sv15")
    assert client.get(MINE).json()["thesis"]["has_council"] is True
    refused(client.post(MINE, files=files), 409, message)
    assert client.get(MINE).json()["thesis"]["scan"] == {"percent": 12, "result": "Đạt"}
    at((due_of(session) + timedelta(days=1)).isoformat())
    refused(client.post(MINE, files=files), 409, message)


def test_student_without_a_round(client_as, files):
    client = client_as("sv01")
    state = client.get(MINE).json()
    assert (state["round"], state["deadline"], state["thesis"]) == (None, None, None)
    message = "Bạn chưa được xếp vào đợt báo cáo nào."
    refused(client.post(MINE, files=files), 409, message)


def test_second_round_has_its_own_thesis(client_as, session, files):
    client = client_as("sv18")
    assert client.get(MINE).json()["deadline"]["due_at"] == due_of(session, 2).isoformat()
    assert client.post(MINE, files=files).json()["round"] == 2
    assert listed(client_as("quantri"), session, number=2) == ["18"]
    assert "18" not in listed(client_as("quantri"), session)


def test_first_round_stays_visible_in_the_second(client_as, session, files):
    enrollment, first = enrollment_of(session, "sv14"), thesis_of(session, "sv14")
    enrollment.round = enrollment.period.rounds[1]
    session.flush()
    client = client_as("sv14")
    state = client.get(MINE).json()
    assert (state["round"], state["thesis"]) == (2, None)
    assert [(item["id"], item["scan"]["percent"]) for item in state["earlier"]] == [(first.id, 35)]

    state = client.post(MINE, files=files).json()
    assert state["thesis"]["id"] != first.id
    assert [item["scan"]["percent"] for item in state["earlier"]] == [35]


def test_two_clicks_make_one_thesis(race, files):
    with race.sessions.begin() as session:
        enrollment_id = enrollment_of(session, "sv12").id
    client = race.sign_in("sv12")
    lock = f'SELECT 1 FROM "SV của đợt" WHERE "mã SV của đợt" = {enrollment_id} FOR UPDATE'
    replies = race.collide(lock, *[lambda: client.post(MINE, files=files)] * 2)
    assert [reply.status_code for reply in replies] == [200, 200]
    with race.sessions.begin() as session:
        query = select(Thesis).where(Thesis.enrollment_id == enrollment_id)
        assert len(session.scalars(query).all()) == 1


def test_admin_lists_theses_by_result(client_as, session):
    admin = client_as("quantri")
    assert listed(admin, session, "Chưa quét") == ["13"]
    assert listed(admin, session, "Chưa đạt") == ["14"]
    assert listed(admin, session, "Đạt") == ["15", "16", "17"]
    assert listed(admin, session) == ["13", "14", "15", "16", "17"]
    round_id = PeriodDB(session).current().rounds[0].id
    row = admin.get("/api/theses", params={"round_id": round_id}).json()[2]
    assert row["student"] == {"code": "49.01.104.915", "name": "Dương Hồng Phúc"}
    assert row["topic"] == "Tóm tắt văn bản tiếng Việt cho báo chí điện tử"
    assert (row["scan"], row["has_council"]) == ({"percent": 12, "result": "Đạt"}, True)


@pytest.mark.parametrize(
    ("percent", "result"),
    [("0", "Đạt"), ("20", "Đạt"), ("21", "Chưa đạt"), (" 100 ", "Chưa đạt")],
)
def test_scan_decides_the_result_and_tells_the_student(client_as, session, scan, percent, result):
    reply = scan(thesis_of(session, "sv13"), percent)
    assert reply.status_code == 200
    assert reply.json()["scan"] == {"percent": int(percent), "result": result}
    assert client_as("sv13").get(MINE).json()["thesis"]["scan"]["result"] == result
    assert listed(client_as("quantri"), session, "Chưa quét") == []

    email = session.scalars(select(Email)).one()
    assert email.recipient.email == "sv13@fit.test"
    assert email.subject == "Kết quả kiểm tra đạo văn khóa luận"
    assert f"tỷ lệ trùng lặp {int(percent)}%, kết quả {result}." in email.body
    assert session.scalars(select(ActivityLog)).all() == []


@pytest.mark.parametrize("percent", [None, "", "-1", "101", "12,5", "12.5", "abc", "²"])
def test_percent_must_be_a_whole_number(session, scan, percent):
    thesis = thesis_of(session, "sv13")
    refused(scan(thesis, percent), 422, WHOLE)
    assert thesis.scan is None


def test_scan_needs_a_pdf_file(session, scan):
    thesis = thesis_of(session, "sv13")
    refused(scan(thesis, "10", file=None), 422, "Hãy chọn tệp kết quả quét.")
    refused(scan(thesis, "10", file="khoa_luan.docx"), 422, "Tệp không đúng định dạng .pdf.")


def test_scanning_again_replaces_the_result_and_is_logged(session, scan):
    thesis = thesis_of(session, "sv14")
    assert scan(thesis, "18").json()["scan"] == {"percent": 18, "result": "Đạt"}
    query = select(ScanResult).where(ScanResult.thesis_id == thesis.id)
    assert session.scalars(query).one().percent == 18
    log = session.scalars(select(ActivityLog)).one()
    assert (log.action, log.user.email) == ("Quét lại khóa luận", "quantri@fit.test")
    assert log.content == "Khóa luận của Hồ Yến Nhi, 49.01.104.914: từ 35% thành 18%"


def test_scan_is_closed_once_a_council_exists(session, scan):
    thesis = thesis_of(session, "sv15")
    message = "Khóa luận đã có hội đồng chấm nên không quét lại được."
    refused(scan(thesis, "35"), 409, message)
    assert (thesis.scan.percent, thesis.scan.result) == (12, "Đạt")


def test_scan_of_a_replaced_version_is_refused(client_as, session, files, scan, at):
    thesis = thesis_of(session, "sv14")
    seen = thesis.submitted_at.isoformat()
    at("2026-12-24T09:12")
    client_as("sv14").post(MINE, files=files)
    refused(scan(thesis, "10", submitted_at=seen), 409, STALE)
    assert client_as("sv14").get(MINE).json()["thesis"]["scan"] is None
    assert session.scalars(select(Email)).all() == []
    assert scan(thesis, "10", submitted_at="2026-12-24T09:12").status_code == 200


def test_student_replaces_the_file_while_the_admin_saves(race, files, sample_file):
    with race.sessions.begin() as session:
        thesis = thesis_of(session, "sv14")
        thesis_id, enrollment_id = thesis.id, thesis.enrollment_id
        seen = thesis.submitted_at.isoformat()
    student, admin = race.sign_in("sv14"), race.sign_in("quantri")
    lock = f'SELECT 1 FROM "SV của đợt" WHERE "mã SV của đợt" = {enrollment_id} FOR UPDATE'
    sent, saved = race.collide(
        lock,
        lambda: student.post(MINE, files=files),
        lambda: admin.post(
            f"/api/theses/{thesis_id}/scan",
            data={"percent": "10", "submitted_at": seen},
            files={"file": sample_file("ket_qua_quet.pdf")},
        ),
    )
    assert sent.status_code == 200
    assert saved.status_code in (200, 409)
    with race.sessions.begin() as session:
        assert session.get(Thesis, thesis_id).scan is None


def test_scan_is_closed_in_an_ended_period(session, scan):
    refused(scan(old_thesis(session), "35"), 409, ENDED)
    assert session.scalars(select(Email)).all() == []


@pytest.mark.parametrize(
    ("owner", "account", "status"),
    [
        ("sv13", "sv13", 200),
        ("sv13", "gv02", 200),
        ("sv13", "bm02", 200),
        ("sv13", "quantri", 200),
        ("sv13", "sv14", 403),
        ("sv13", "gv01", 403),
        ("sv13", "bm01", 403),
        ("sv13", "bcnkhoa", 403),
        ("sv15", "gv05", 200),
        ("sv15", "gv06", 200),
        ("sv15", "gv03", 403),
        ("sv17", "gv05", 200),
    ],
)
def test_who_may_download(client_as, session, owner, account, status):
    path = f"/api/theses/{thesis_of(session, owner).id}/files"
    assert client_as(account).get(f"{path}/pdf").status_code == status


def test_downloaded_files_are_named_after_the_student(client_as, session):
    client, path = client_as("sv14"), f"/api/theses/{thesis_of(session, 'sv14').id}/files"
    for kind, name in (
        ("docx", "Khoa_luan_49.01.104.914.docx"),
        ("pdf", "Khoa_luan_49.01.104.914.pdf"),
        ("scan", "Ket_qua_quet_49.01.104.914.pdf"),
    ):
        reply = client.get(f"{path}/{kind}")
        assert name in reply.headers["content-disposition"]
        assert reply.content


def test_files_that_do_not_exist(client_as, session):
    client, path = client_as("sv13"), f"/api/theses/{thesis_of(session, 'sv13').id}/files"
    refused(client.get(f"{path}/scan"), 404, "Không tìm thấy tệp.")
    refused(client.get(f"{path}/exe"), 404, "Không tìm thấy tệp.")
    refused(client.get("/api/theses/999999/files/pdf"), 404, "Không tìm thấy khóa luận.")


def test_unknown_round(client_as):
    reply = client_as("quantri").get("/api/theses", params={"round_id": 999999})
    refused(reply, 404, "Không tìm thấy đợt báo cáo.")


def test_wrong_role(client_as, session, files):
    thesis = thesis_of(session, "sv13")
    assert client_as("gv02").get(MINE).status_code == 403
    assert client_as("gv02").post(MINE, files=files).status_code == 403
    round_id = thesis.round_id
    assert client_as("sv13").get("/api/theses", params={"round_id": round_id}).status_code == 403
    assert client_as("gv02").post(f"/api/theses/{thesis.id}/scan").status_code == 403


def test_waiting_time_orders_the_list(client_as, session):
    thesis = thesis_of(session, "sv17")
    thesis.submitted_at = datetime(2026, 1, 1, 8, 0)
    session.flush()
    assert listed(client_as("quantri"), session, "Đạt")[0] == "17"
