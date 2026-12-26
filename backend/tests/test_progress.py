from datetime import date, timedelta
from io import BytesIO
from unicodedata import normalize
from urllib.parse import unquote
from zipfile import ZipFile

import pytest
from sqlalchemy import select

from app.business.log import Email
from app.business.outline import Outline
from app.business.period import Enrollment, Period
from app.business.report import ProgressReport, percent_of
from app.business.status import RoleName
from app.business.supervisor import Supervisor
from app.config import settings
from app.data.period import EnrollmentDB, PeriodDB
from app.data.user import UserDB
from tests.test_answered_forms import grant
from tests.test_forms import confirm, outline_waiting
from tests.test_topics import refused

MINE = "/api/progress/mine"
LIST = "/api/progress"
WORK = {"work_done": "Cài đặt xong phần tìm kiếm.", "problems": "Máy chạy chậm."}


def enrollment_of(session, account) -> Enrollment:
    student = UserDB(session).read_by_email(f"{account}@fit.test")
    return EnrollmentDB(session).read_of(PeriodDB(session).current(), student)


def path_of(session, account):
    return f"{LIST}/{enrollment_of(session, account).id}"


def plan_of(client):
    return [task["id"] for task in client.get(MINE).json()["plan"]]


def send(client, tasks=(), files=(), **more):
    parts = [("files", file) for file in files]
    return client.post(MINE, data={**WORK, "task_ids": list(tasks), **more}, files=parts)


def attach(client, *files):
    reply = send(client, files=files)
    assert reply.status_code == 201, reply.text
    return reply.json()["reports"][0]


def file_path(report, index=0):
    return f"{LIST}/reports/{report['id']}/files/{report['files'][index]['id']}"


def archive(*names):
    data = BytesIO()
    with ZipFile(data, "w") as made:
        for name in names:
            made.writestr(name, "")
    return data.getvalue()


def stored():
    return {path.name for path in settings.storage_dir.iterdir()}


def names(client, scope=None):
    rows = client.get(LIST).json()
    return {row["name"] for row in rows if scope is None or scope in row["scopes"]}


def comment(client, report_id, text="Em làm tiếp phần đánh giá."):
    return client.put(f"{LIST}/reports/{report_id}/comment", json={"comment": text})


@pytest.mark.parametrize(
    ("done", "total", "percent"),
    [(2, 8, 25), (1, 6, 17), (1, 8, 13), (3, 8, 38), (1, 3, 33), (0, 5, 0), (5, 5, 100)],
)
def test_percent_is_rounded_half_up(done, total, percent):
    assert percent_of(done, total) == percent


def test_nothing_is_measured_without_a_plan():
    assert percent_of(0, 0) is None


def test_report_is_saved_with_the_percent(client_as, session, at):
    student, sent_on = client_as("sv25"), date.today() + timedelta(days=1)
    at(f"{sent_on}T09:00")
    first, second, *_ = plan_of(student)
    reply = send(student, [second, first])
    assert reply.status_code == 201
    [report] = reply.json()["reports"]
    assert (report["sent_on"], report["percent"], report["task_ids"]) == (
        sent_on.isoformat(),
        40,
        [first, second],
    )
    assert (report["work_done"], report["problems"]) == (WORK["work_done"], WORK["problems"])
    assert (report["comments"], reply.json()["can_comment"]) == ([], False)
    assert session.scalars(select(Email)).all() == []


def test_newest_report_comes_first_and_old_ones_stay(client_as):
    student = client_as("sv12")
    before = student.get(MINE).json()["reports"]
    assert [item["percent"] for item in before] == [60, 40, 20]
    first, *_ = plan_of(student)
    after = send(student, [first], problems="  ").json()["reports"]
    assert (after[0]["percent"], after[0]["problems"]) == (20, None)
    assert after[1:] == before


def test_report_without_an_approved_outline_has_no_percent(client_as, session, ink):
    for account in ("sv08", "sv09"):
        student = client_as(account)
        assert plan_of(student) == []
        assert send(student).json()["reports"][0]["percent"] is None
    outline = outline_waiting(client_as("gv02"))["id"]
    for approver in ("gv02", "bm02", "bcnkhoa"):
        confirm(client_as(approver), outline, ink)
    student = client_as("sv09")
    assert len(plan_of(student)) == 5
    reports = send(student, plan_of(student)[:1]).json()["reports"]
    assert [item["percent"] for item in reports] == [20, None]


def test_work_done_is_needed(client_as):
    refused(send(client_as("sv12"), work_done=" \n "), 422, "Hãy nhập nội dung đã làm.")
    assert len(client_as("sv12").get(MINE).json()["reports"]) == 3


def test_only_tasks_of_the_own_plan_are_marked(client_as):
    [other, *_] = plan_of(client_as("sv13"))
    message = "Công việc này không có trong kế hoạch của bạn."
    for tasks in ([other], [*plan_of(client_as("sv12")), 999999]):
        refused(send(client_as("sv12"), tasks), 422, message)
    refused(send(client_as("sv08"), [other]), 422, message)


@pytest.mark.parametrize("account", ["sv01", "sv04", "sv06", "sv07"])
def test_reports_start_after_the_registration(client_as, account):
    student = client_as(account)
    assert student.get(MINE).json() is None
    message = "Bạn gửi báo cáo tiến độ sau khi phiếu đăng ký được BCN Khoa đồng ý."
    refused(send(student), 409, message)


def test_task_marked_twice_counts_once(client_as):
    student = client_as("sv25")
    [first, *_] = plan_of(student)
    assert send(student, [first, first]).json()["reports"][0]["percent"] == 20


def test_supervisor_sees_only_own_students(client_as, session):
    assert names(client_as("gv04")) == {
        "Hồ Yến Nhi",
        "Phan Nhật Quang",
        "Lâm Khánh Vân",
        "Nguyễn Đình Phong",
    }
    assert names(client_as("gv05")) == {"Tạ Thanh Tâm"}
    assert names(client_as("gv07")) == set()
    assert client_as("gv04").get(path_of(session, "sv14")).status_code == 200
    assert client_as("gv04").get(path_of(session, "sv12")).status_code == 403


def test_department_sees_students_of_its_topics(client_as, session):
    head = client_as("bm04")
    assert names(head) == names(client_as("gv04"))
    assert {tuple(row["scopes"]) for row in head.get(LIST).json()} == {("department",)}
    assert head.get(path_of(session, "sv14")).status_code == 200
    assert head.get(path_of(session, "sv12")).status_code == 403


def test_dean_sees_every_student_with_a_topic(client_as, session):
    dean = client_as("bcnkhoa")
    done = {*range(8, 19), *range(23, 31)}
    assert {int(row["code"][-2:]) for row in dean.get(LIST).json()} == done
    assert dean.get(path_of(session, "sv12")).status_code == 200


def test_person_with_two_roles_sees_both_groups(client_as, session):
    guided = enrollment_of(session, "sv12")
    lecturer = UserDB(session).read_by_email("bm02@fit.test")
    session.add(Supervisor(role="GVHD phụ", enrollment=guided, lecturer=lecturer))
    session.flush()
    head = client_as("bm02")
    assert names(head, "guided") == {"Mai Thảo Nguyên"}
    assert "Mai Thảo Nguyên" not in names(head, "department")
    assert names(head, "department") == names(client_as("bm02")) - {"Mai Thảo Nguyên"}
    grant(session, "gv01", RoleName.DEPARTMENT)
    row = next(it for it in client_as("gv01").get(LIST).json() if it["name"] == "Mai Thảo Nguyên")
    assert row["scopes"] == ["guided", "department"]


def test_list_tells_the_latest_report(client_as, session):
    rows = {row["code"][-2:]: row for row in client_as("bcnkhoa").get(LIST).json()}
    latest = client_as("sv12").get(MINE).json()["reports"][0]
    assert (rows["12"]["percent"], rows["12"]["done"], rows["12"]["total"]) == (60, 3, 5)
    assert (rows["12"]["sent_on"], rows["12"]["commented"]) == (latest["sent_on"], False)
    assert (rows["12"]["step"], rows["12"]["finished"]) == ("Đang làm khóa luận", False)
    assert (rows["24"]["percent"], rows["24"]["sent_on"], rows["24"]["total"]) == (None, None, 5)
    assert (rows["08"]["percent"], rows["08"]["total"]) == (None, 0)
    assert rows["08"]["sent_on"] is not None
    assert (rows["17"]["commented"], rows["17"]["finished"]) == (True, True)
    assert (rows["15"]["step"], rows["15"]["finished"]) == ("Chờ bảo vệ", True)


def test_viewer_reads_the_plan_and_every_report(client_as, session):
    path, own = path_of(session, "sv12"), client_as("sv12").get(MINE).json()
    for account, may_comment in (("gv01", True), ("bm01", False), ("bcnkhoa", False)):
        seen = client_as(account).get(path).json()
        assert seen["can_comment"] is may_comment
        assert (seen["reports"], seen["plan"]) == (own["reports"], own["plan"])
    outline = session.scalars(
        select(Outline).where(Outline.enrollment_id == enrollment_of(session, "sv12").id)
    ).one()
    assert seen["outline_id"] == outline.id
    assert client_as("bcnkhoa").get(f"/api/forms/{outline.id}").status_code == 200


def test_outline_not_yet_sent_is_not_linked(client_as, session):
    client_as("sv08").put("/api/outlines/mine", json={"weeks": 12, "tasks": []})
    assert client_as("gv01").get(path_of(session, "sv08")).json()["outline_id"] is None


def test_supervisor_comments_and_the_student_reads_it(client_as):
    student, lecturer = client_as("sv12"), client_as("gv01")
    latest = student.get(MINE).json()["reports"][0]
    reply = comment(lecturer, latest["id"], "  Kết quả tốt.\nEm viết chương 3.  ")
    assert reply.status_code == 200
    [given] = student.get(MINE).json()["reports"][0]["comments"]
    assert (given["name"], given["text"]) == ("Trần Quốc Bảo", "Kết quả tốt.\nEm viết chương 3.")
    comment(lecturer, latest["id"], "Em viết chương 3 trước ngày 10.")
    [changed] = student.get(MINE).json()["reports"][0]["comments"]
    assert changed["text"] == "Em viết chương 3 trước ngày 10."
    row = next(it for it in lecturer.get(LIST).json() if it["name"] == "Mai Thảo Nguyên")
    assert row["commented"] is True


def test_two_supervisors_keep_their_own_comments(client_as, session):
    report = client_as("sv17").get(MINE).json()["reports"][0]
    before = {item["name"]: item["text"] for item in report["comments"]}
    assert list(before) == ["Trần Quốc Bảo", "Bùi Đức Trí"]
    comment(client_as("gv05"), report["id"], "Bài trình bày tốt.")
    after = client_as("sv17").get(MINE).json()["reports"][0]["comments"]
    assert [item["text"] for item in after] == [before["Trần Quốc Bảo"], "Bài trình bày tốt."]


def test_comment_is_emailed_to_the_student(client_as, session):
    lecturer, report = client_as("gv01"), client_as("sv12").get(MINE).json()["reports"][0]
    comment(lecturer, report["id"], "Kết quả tốt.\nEm viết chương 3.")
    [email] = session.scalars(select(Email)).all()
    day = f"{date.fromisoformat(report['sent_on']):%d/%m/%Y}"
    assert (email.recipient.email, email.subject) == (
        "sv12@fit.test",
        f"Góp ý báo cáo tiến độ ngày {day}",
    )
    assert f"Trần Quốc Bảo góp ý báo cáo tiến độ ngày {day} của bạn." in email.body
    assert "Góp ý: Kết quả tốt.\nEm viết chương 3." in email.body
    assert email.body.endswith("/my-progress")


def test_unchanged_comment_is_not_emailed_again(client_as, session):
    lecturer, report = client_as("gv01"), client_as("sv12").get(MINE).json()["reports"][0]
    for text in ("Em làm tốt.", " Em làm tốt. ", "Em làm rất tốt."):
        assert comment(lecturer, report["id"], text).status_code == 200
    emails = session.scalars(select(Email).order_by(Email.id)).all()
    assert ["Em làm rất tốt." in email.body for email in emails] == [False, True]


@pytest.mark.parametrize("account", ["bm01", "bcnkhoa", "gv02", "sv12", "quantri"])
def test_only_supervisors_comment(client_as, session, account):
    report = client_as("sv12").get(MINE).json()["reports"][0]
    assert comment(client_as(account), report["id"]).status_code == 403
    assert client_as("sv12").get(MINE).json()["reports"][0]["comments"] == []


def test_empty_comment_and_missing_report(client_as):
    report = client_as("sv12").get(MINE).json()["reports"][0]
    refused(comment(client_as("gv01"), report["id"], "   "), 422, "Hãy nhập góp ý.")
    refused(comment(client_as("gv01"), 999999), 404, "Không tìm thấy báo cáo tiến độ.")


def test_reports_of_an_ended_period_are_read_only(client_as, session, at):
    path, last = path_of(session, "sv12"), PeriodDB(session).current().last_deadline()
    report = client_as("sv12").get(MINE).json()["reports"][0]
    at((last.due_at + timedelta(seconds=1)).isoformat())
    message = "Đợt khóa luận đã kết thúc nên không sửa được."
    refused(comment(client_as("gv01"), report["id"]), 409, message)
    seen = client_as("gv01").get(path)
    assert (seen.status_code, seen.json()["can_comment"]) == (200, False)
    refused(send(client_as("sv12")), 409, "Chưa có đợt khóa luận đang mở.")


@pytest.mark.parametrize("account", ["sv12", "quantri", "thukykhoa", "hotro"])
def test_other_roles_do_not_follow_students(client_as, session, account):
    assert client_as(account).get(LIST).status_code == 403
    assert client_as(account).get(path_of(session, "sv12")).status_code == 403


def test_only_students_send_reports(client_as):
    assert client_as("gv01").get(MINE).status_code == 403
    assert send(client_as("gv01")).status_code == 403
    refused(client_as("cu01").get(MINE), 409, "Bạn chưa có trong đợt khóa luận này.")


def test_unknown_student(client_as):
    refused(client_as("bcnkhoa").get(f"{LIST}/999999"), 404, "Không tìm thấy SV.")


def test_student_without_a_topic_is_not_followed(client_as, session):
    for account in ("sv01", "sv04", "sv06"):
        assert client_as("bcnkhoa").get(path_of(session, account)).status_code == 403


def test_students_of_an_ended_period_are_not_listed(client_as, session):
    query = select(Enrollment.id).join(Enrollment.period).where(Period.ended_on.is_not(None))
    listed = {row["id"] for row in client_as("bcnkhoa").get(LIST).json()}
    assert listed.isdisjoint(session.scalars(query).all())


def test_two_supervisors_commenting_at_once(race):
    with race.sessions.begin() as session:
        report = session.scalars(
            select(ProgressReport).where(
                ProgressReport.enrollment_id == enrollment_of(session, "sv17").id
            )
        ).one()
        report_id, report.comment = report.id, None
    clients = [race.sign_in("gv01"), race.sign_in("gv05")]
    replies = race.collide(
        f"SELECT 1 FROM progress_reports WHERE id = {report_id} FOR UPDATE",
        *(
            lambda c=client, n=number: comment(c, report_id, f"Góp ý {n}")
            for number, client in enumerate(clients)
        ),
    )
    assert [reply.status_code for reply in replies] == [200, 200]
    seen = race.sign_in("sv17").get(MINE).json()["reports"][0]["comments"]
    assert [item["text"] for item in seen] == ["Góp ý 0", "Góp ý 1"]


KINDS = ".docx, .pdf, .pptx, .xlsx, .zip, .png, .jpg"
PNG, JPG = b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff\xe0"


def test_attached_files_are_downloaded_as_sent(client_as, sample_file):
    docx, pdf = sample_file("khoa_luan.docx"), sample_file("khoa_luan.pdf")
    report = attach(client_as("sv17"), ("Nháp chương 2.docx", docx[1]), ("Bản in.pdf", pdf[1]))
    assert [item["name"] for item in report["files"]] == ["Nháp chương 2.docx", "Bản in.pdf"]
    for account in ("sv17", "gv01", "gv05", "bm01", "bcnkhoa"):
        reply = client_as(account).get(file_path(report))
        assert (reply.status_code, reply.content) == (200, docx[1])
        assert "Nháp chương 2.docx" in unquote(reply.headers["content-disposition"])
        assert reply.headers["content-disposition"].startswith("attachment")
    assert client_as("sv17").get(file_path(report, 1)).content == pdf[1]


@pytest.mark.parametrize("account", ["sv12", "gv02", "bm02", "quantri", "thukykhoa"])
def test_others_cannot_download_attached_files(client_as, sample_file, account):
    report = attach(client_as("sv17"), sample_file("khoa_luan.pdf"))
    assert client_as(account).get(file_path(report)).status_code == 403


def test_file_is_read_only_through_its_own_report(client_as, sample_file):
    student = client_as("sv12")
    first, second = (attach(student, sample_file(name)) for name in ("khoa_luan.pdf",) * 2)
    path = f"{LIST}/reports/{first['id']}/files/{second['files'][0]['id']}"
    refused(student.get(path), 404, "Không tìm thấy tệp.")
    refused(student.get(f"{LIST}/reports/999999/files/1"), 404, "Không tìm thấy báo cáo tiến độ.")


@pytest.mark.parametrize(
    ("name", "data", "shown"),
    [
        ("trinh_bay.pptx", archive("ppt/presentation.xml"), "trinh_bay.pptx"),
        ("so_lieu.xlsx", archive("xl/workbook.xml"), "so_lieu.xlsx"),
        ("ma_nguon.ZIP", archive("main.py"), "ma_nguon.zip"),
        ("man_hinh.png", PNG, "man_hinh.png"),
        ("anh_chup.JPEG", JPG, "anh_chup.jpg"),
        ("C:\\Khoa luan\\nhap.pdf", b"%PDF-1.7", "nhap.pdf"),
        ("../../nhap.pdf", b"%PDF-1.7", "nhap.pdf"),
        (normalize("NFD", "Bản nháp.pdf"), b"%PDF-1.7", "Bản nháp.pdf"),
        (f"{'a' * 240}.pdf", b"%PDF-1.7", f"{'a' * 200}.pdf"),
    ],
)
def test_accepted_kinds_and_names(client_as, name, data, shown):
    report = attach(client_as("sv12"), (name, data))
    assert [item["name"] for item in report["files"]] == [shown]
    assert client_as("sv12").get(file_path(report)).content == data


@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("chay.exe", b"MZ"),
        ("trang.html", b"<script>"),
        ("khong_duoi", b"%PDF-1.7"),
        ("gia.pdf", b"MZ"),
        ("gia.docx", archive("main.py")),
        ("gia.pptx", b"PK\x03\x04 hong"),
    ],
)
def test_one_bad_file_stops_the_whole_report(client_as, sample_file, name, data):
    student = client_as("sv12")
    before, kept = student.get(MINE).json()["reports"], stored()
    reply = send(student, files=[sample_file("khoa_luan.pdf"), (name, data)])
    refused(reply, 422, f"{name}: Tệp không đúng định dạng {KINDS}.")
    assert student.get(MINE).json()["reports"] == before
    assert stored() == kept


def test_files_are_limited_in_number_and_size(client_as, session, monkeypatch):
    student, period = client_as("sv12"), PeriodDB(session).current()
    small = [(f"{number}.pdf", b"%PDF-1.7") for number in range(6)]
    refused(send(student, files=small), 422, "Mỗi báo cáo đính kèm tối đa 5 tệp.")
    assert len(attach(student, *small[:5])["files"]) == 5

    period.max_file_mb = 1
    session.flush()
    full = b"%PDF-".ljust(1024 * 1024, b" ")
    message = "lon.pdf: Tệp lớn hơn giới hạn 1 MB của đợt."
    refused(send(student, files=[("lon.pdf", full + b" ")]), 422, message)
    assert student.get(MINE).json()["max_file_mb"] == 1
    monkeypatch.setattr("app.business.report.MAX_TOTAL_MB", 2)
    assert len(attach(student, ("a.pdf", full), ("b.pdf", full))["files"]) == 2
    three = [(f"{name}.pdf", full) for name in "abc"]
    refused(send(student, files=three), 422, "Các tệp đính kèm cộng lại không quá 2 MB.")


def test_files_are_not_kept_when_the_report_is_incomplete(client_as, sample_file):
    kept = stored()
    reply = send(client_as("sv12"), files=[sample_file("khoa_luan.pdf")], work_done=" ")
    refused(reply, 422, "Hãy nhập nội dung đã làm.")
    assert stored() == kept


def test_sample_report_has_files(client_as):
    latest, *earlier = client_as("sv12").get(MINE).json()["reports"]
    assert [item["name"] for item in latest["files"]] == ["Nháp chương 2.docx", "Nháp chương 2.pdf"]
    assert [item["files"] for item in earlier] == [[], []]
