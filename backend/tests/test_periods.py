from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.business.log import ActivityLog, Email
from app.data.period import PeriodDB
from sample.load import ENROLLED

ENDED = "Đợt khóa luận đã kết thúc nên không sửa được."
TAKEN = "Năm học này đã có đợt khóa luận."


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


def period_of(admin, year):
    return next(item for item in admin.get("/api/periods").json() if item["year"] == year)


def deadlines_of(admin, year):
    period = period_of(admin, year)
    return admin.get(f"/api/periods/{period['id']}/deadlines").json()


def set_due(admin, year, index, due_at):
    path = f"/api/periods/{period_of(admin, year)['id']}/deadlines"
    deadline = admin.get(path).json()[index]
    return admin.put(f"{path}/{deadline['id']}", json={"due_at": due_at})


def after(due_at, **later):
    return (datetime.fromisoformat(due_at) + timedelta(**later)).isoformat()


def refused(reply, status, message):
    assert (reply.status_code, reply.json()) == (status, {"detail": message})


def test_periods_are_listed_newest_first(admin):
    periods = admin.get("/api/periods").json()
    assert [(item["year"], item["current"], item["ended_on"]) for item in periods] == [
        ("2026 – 2027", True, None),
        ("2025 – 2026", False, "2026-08-31"),
    ]


def test_new_period_has_two_rounds_and_eight_open_deadlines(admin, session):
    reply = admin.post("/api/periods", json={"start_year": 2027})
    assert reply.status_code == 201
    period = reply.json()
    assert (period["year"], period["remind_days"], period["max_file_mb"]) == ("2027 – 2028", 3, 20)
    assert period["current"] is False
    assert [item.number for item in PeriodDB(session).read(period["id"]).rounds] == [1, 2]
    deadlines = deadlines_of(admin, "2027 – 2028")
    assert [(item["name"], item["round"], item["required"]) for item in deadlines] == [
        ("Đăng ký đề tài", None, True),
        ("Nộp đề cương", None, True),
        ("Nộp đề cương đã chỉnh sửa", None, False),
        ("Nộp khóa luận", 1, True),
        ("Nộp đơn gia hạn", 1, False),
        ("Nộp bản hoàn chỉnh", 1, True),
        ("Nộp khóa luận", 2, True),
        ("Nộp bản hoàn chỉnh", 2, True),
    ]
    assert all(item["due_at"] is None and not item["locked"] for item in deadlines)


def test_next_year_does_not_replace_the_current_period(admin, session):
    admin.post("/api/periods", json={"start_year": 2027})
    assert PeriodDB(session).current().year == "2026 – 2027"


@pytest.mark.parametrize(
    ("start_year", "message"),
    [
        (2026, TAKEN),
        (2025, TAKEN),
        (2020, "Năm học này đã qua nên không tạo được đợt."),
    ],
)
def test_taken_and_passed_years_are_refused(admin, session, start_year, message):
    refused(admin.post("/api/periods", json={"start_year": start_year}), 409, message)
    assert PeriodDB(session).current().year == "2026 – 2027"
    assert len(admin.get("/api/periods").json()) == 2


def test_two_admins_creating_the_same_year(admin, monkeypatch):
    monkeypatch.setattr(PeriodDB, "has_year", lambda self, year: False)
    refused(admin.post("/api/periods", json={"start_year": 2026}), 409, TAKEN)


@pytest.mark.parametrize("start_year", [None, 1999, 2101])
def test_start_year_must_make_sense(admin, start_year):
    reply = admin.post("/api/periods", json={"start_year": start_year})
    refused(reply, 422, "Năm bắt đầu không hợp lệ.")


def test_parameters_are_saved(admin):
    path = f"/api/periods/{period_of(admin, '2026 – 2027')['id']}/parameters"
    for remind_days, max_file_mb in ((1, 100), (30, 1)):
        body = {"remind_days": remind_days, "max_file_mb": max_file_mb}
        assert admin.put(path, json=body).status_code == 200
        saved = period_of(admin, "2026 – 2027")
        assert (saved["remind_days"], saved["max_file_mb"]) == (remind_days, max_file_mb)


def test_extension_is_saved(admin):
    path = f"/api/periods/{period_of(admin, '2026 – 2027')['id']}/extension"
    reply = admin.put(path, json={"months": 3, "until": "2027-09-30"})
    assert reply.status_code == 200
    saved = period_of(admin, "2026 – 2027")
    assert (saved["extension_months"], saved["extension_until"]) == (3, "2027-09-30")


@pytest.mark.parametrize(
    ("path", "body", "message"),
    [
        ("parameters", {"remind_days": 0, "max_file_mb": 20}, "Số ngày nhắc phải từ 1 đến 30."),
        ("parameters", {"remind_days": 31, "max_file_mb": 20}, "Số ngày nhắc phải từ 1 đến 30."),
        ("parameters", {"max_file_mb": 20}, "Số ngày nhắc phải từ 1 đến 30."),
        (
            "parameters",
            {"remind_days": 3, "max_file_mb": 0},
            "Dung lượng tệp phải từ 1 đến 100 MB.",
        ),
        (
            "parameters",
            {"remind_days": 3, "max_file_mb": 101},
            "Dung lượng tệp phải từ 1 đến 100 MB.",
        ),
        (
            "extension",
            {"months": 0, "until": "2027-09-30"},
            "Số tháng gia hạn phải từ 1 đến 12.",
        ),
        (
            "extension",
            {"months": 13, "until": "2027-09-30"},
            "Số tháng gia hạn phải từ 1 đến 12.",
        ),
        ("extension", {"months": 3, "until": None}, "Hãy nhập ngày kết thúc gia hạn."),
    ],
)
def test_parameters_and_extension_are_checked(admin, path, body, message):
    period = period_of(admin, "2026 – 2027")
    refused(admin.put(f"/api/periods/{period['id']}/{path}", json=body), 422, message)


def test_ended_period_is_read_only(admin):
    path = f"/api/periods/{period_of(admin, '2025 – 2026')['id']}"
    body = {"remind_days": 3, "max_file_mb": 20}
    refused(admin.put(f"{path}/parameters", json=body), 409, ENDED)
    body = {"months": 3, "until": "2027-09-30"}
    refused(admin.put(f"{path}/extension", json=body), 409, ENDED)
    refused(set_due(admin, "2025 – 2026", 0, "2027-01-20T23:59"), 409, ENDED)


def test_changing_a_deadline_emails_every_student_and_is_logged(admin, session):
    old = deadlines_of(admin, "2026 – 2027")[3]["due_at"]
    reply = set_due(admin, "2026 – 2027", 3, "2027-03-05T17:00")
    assert reply.status_code == 200
    assert (reply.json()["due_at"], reply.json()["locked"]) == ("2027-03-05T17:00:00", False)

    emails = session.scalars(select(Email)).all()
    assert len(emails) == len(ENROLLED)
    assert len({email.recipient_id for email in emails}) == len(ENROLLED)
    assert {email.subject for email in emails} == {"Hạn nộp: Nộp khóa luận"}
    change = f"từ {datetime.fromisoformat(old):%H:%M %d/%m/%Y} thành 17:00 05/03/2027"
    assert emails[0].body.startswith(f"Chào {emails[0].recipient.name},")
    assert f"“Nộp khóa luận, đợt báo cáo 1” {change}." in emails[0].body

    log = session.scalars(select(ActivityLog)).one()
    assert (log.action, log.user.email) == ("Đổi hạn nộp", "quantri@fit.test")
    assert log.content == f"Nộp khóa luận, đợt báo cáo 1, năm học 2026 – 2027: {change}"


def test_saving_the_same_deadline_sends_nothing(admin, session):
    due_at = deadlines_of(admin, "2026 – 2027")[1]["due_at"]
    reply = set_due(admin, "2026 – 2027", 1, due_at)
    assert (reply.status_code, reply.json()["due_at"]) == (200, due_at)
    assert session.scalars(select(Email)).all() == []
    assert session.scalars(select(ActivityLog)).all() == []


def test_first_deadline_is_not_logged(admin, session):
    admin.post("/api/periods", json={"start_year": 2027})
    assert set_due(admin, "2027 – 2028", 0, "2027-10-15T23:59").status_code == 200
    assert deadlines_of(admin, "2027 – 2028")[0]["due_at"] == "2027-10-15T23:59:00"
    assert session.scalars(select(ActivityLog)).all() == []
    assert session.scalars(select(Email)).all() == []


def test_deadline_in_the_past_locks_until_it_moves_later(admin, at):
    at("2027-01-10T08:00")
    assert set_due(admin, "2026 – 2027", 1, "2027-01-09T23:59").json()["locked"] is True
    assert set_due(admin, "2026 – 2027", 1, "2027-01-11T23:59").json()["locked"] is False


def test_empty_deadline_is_refused(admin):
    refused(set_due(admin, "2026 – 2027", 0, None), 422, "Hãy nhập hạn nộp.")


def test_period_ends_after_its_last_deadline(admin, client_as, at):
    due_at = deadlines_of(admin, "2026 – 2027")[7]["due_at"]
    at(due_at)
    assert client_as("gv01").get("/api/auth/me").json()["period"]["year"] == "2026 – 2027"
    at(after(due_at, seconds=1))
    assert client_as("gv01").get("/api/auth/me").json()["period"] is None
    assert period_of(admin, "2026 – 2027")["ended_on"] == due_at[:10]


def test_next_period_takes_over_when_the_current_one_ends(admin, session, at):
    admin.post("/api/periods", json={"start_year": 2027})
    at(after(deadlines_of(admin, "2026 – 2027")[7]["due_at"], days=1))
    assert PeriodDB(session).current().year == "2027 – 2028"


def test_moving_the_last_deadline_ends_and_reopens_the_period(admin, session, at):
    at("2027-01-10T08:00")
    assert set_due(admin, "2026 – 2027", 7, "2027-01-08T23:59").json()["locked"] is True
    assert period_of(admin, "2026 – 2027")["ended_on"] == "2027-01-08"
    assert PeriodDB(session).find_current() is None
    refused(set_due(admin, "2026 – 2027", 0, "2027-02-01T23:59"), 409, ENDED)

    assert set_due(admin, "2026 – 2027", 7, "2027-02-01T23:59").status_code == 200
    assert period_of(admin, "2026 – 2027")["ended_on"] is None
    assert PeriodDB(session).current().year == "2026 – 2027"


def test_every_deadline_is_locked_while_the_period_is_ended(admin, at):
    at("2027-01-10T08:00")
    before = [item["locked"] for item in deadlines_of(admin, "2026 – 2027")]
    assert False in before
    set_due(admin, "2026 – 2027", 7, "2027-01-08T23:59")
    assert all(item["locked"] for item in deadlines_of(admin, "2026 – 2027"))
    set_due(admin, "2026 – 2027", 7, "2027-06-30T23:59")
    assert [item["locked"] for item in deadlines_of(admin, "2026 – 2027")] == before


def test_period_with_a_later_one_in_use_cannot_reopen(admin, session):
    refused(set_due(admin, "2025 – 2026", 7, "2027-12-31T23:59"), 409, ENDED)
    assert period_of(admin, "2025 – 2026")["ended_on"] == "2026-08-31"
    assert session.scalars(select(Email)).all() == []


def test_rounds_start_with_the_current_period(admin, client_as):
    admin.post("/api/periods", json={"start_year": 2027})
    for account in ("quantri", "bcnkhoa", "thukykhoa"):
        rounds = client_as(account).get("/api/periods/rounds").json()
        assert [(item["year"], item["number"], item["ended"]) for item in rounds] == [
            ("2026 – 2027", 1, False),
            ("2026 – 2027", 2, False),
            ("2027 – 2028", 1, False),
            ("2027 – 2028", 2, False),
            ("2025 – 2026", 1, True),
            ("2025 – 2026", 2, True),
        ]


def test_deadline_must_belong_to_the_period(admin):
    old = deadlines_of(admin, "2025 – 2026")[7]["id"]
    path = f"/api/periods/{period_of(admin, '2026 – 2027')['id']}/deadlines/{old}"
    reply = admin.put(path, json={"due_at": "2027-01-20T23:59"})
    refused(reply, 404, "Không tìm thấy lần nộp.")


def test_unknown_period(admin):
    refused(admin.get("/api/periods/999999/deadlines"), 404, "Không tìm thấy đợt khóa luận.")


def test_only_the_admin_manages_periods(client_as, admin):
    period = period_of(admin, "2026 – 2027")
    lecturer = client_as("gv01")
    assert lecturer.get("/api/periods").status_code == 403
    assert lecturer.get("/api/periods/rounds").status_code == 403
    assert lecturer.post("/api/periods", json={"start_year": 2027}).status_code == 403
    path = f"/api/periods/{period['id']}"
    assert client_as("bcnkhoa").get(f"{path}/deadlines").status_code == 403
    assert client_as("bcnkhoa").put(f"{path}/parameters", json={}).status_code == 403
    assert client_as("bcnkhoa").put(f"{path}/extension", json={}).status_code == 403
    assert client_as("bcnkhoa").put(f"{path}/deadlines/1", json={}).status_code == 403
