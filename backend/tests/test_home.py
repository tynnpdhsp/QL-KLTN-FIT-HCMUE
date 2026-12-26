from datetime import timedelta

import pytest
from sqlalchemy import select

from app.business.remuneration import Regulation, RegulationQuota
from app.data.period import PeriodDB
from sample.load import ENROLLED
from tests.test_forms import confirm, waiting_of
from tests.test_outlines import RECORD, minutes_path
from tests.test_registrations import form_of


def cards(client):
    return {card["label"]: card["value"] for card in client.get("/api/home").json()["cards"]}


@pytest.mark.parametrize(
    ("account", "count"),
    [("gv01", 1), ("gv02", 2), ("gv07", 1), ("bm01", 1), ("bm02", 1), ("bcnkhoa", 1), ("gv06", 2)],
)
def test_each_approver_has_waiting_forms(client_as, account, count):
    assert cards(client_as(account))["Biểu mẫu chờ xác nhận"] == count


def test_nobody_else_is_waited_for(client_as):
    assert cards(client_as("gv05"))["Biểu mẫu chờ xác nhận"] == 0


def test_department_sees_its_waiting_topics(client_as):
    assert cards(client_as("bm01"))["Đề tài chờ duyệt"] == 1
    assert cards(client_as("bm03"))["Đề tài chờ duyệt"] == 0


def test_staff_cards(client_as):
    expected = {"SV của đợt": len(ENROLLED), "Đề tài đã duyệt": 30, "Khóa luận đã nộp": 6}
    assert cards(client_as("quantri")) == expected
    assert cards(client_as("thukykhoa")) == expected
    assert cards(client_as("bcnkhoa")) == {"Biểu mẫu chờ xác nhận": 1, **expected}
    notes = [card["note"] for card in client_as("quantri").get("/api/home").json()["cards"]]
    assert notes == ["2 SV chưa đăng ký", "6 đề tài còn trống", "1 khóa luận chưa quét"]


@pytest.mark.parametrize(
    ("account", "guided", "note"),
    [
        ("gv01", 6, "tính 5,5 trên mức tối đa 9 SV"),
        ("gv05", 1, "tính 0,5 trên mức tối đa 3 SV"),
    ],
)
def test_lecturer_sees_guided_students_and_the_limit(client_as, account, guided, note):
    home = client_as(account).get("/api/home").json()
    card = next(card for card in home["cards"] if card["label"] == "SV đang hướng dẫn")
    assert (card["value"], card["note"]) == (guided, note)
    assert len(home["students"]) == guided
    last = home["students"][-1]
    assert (last["name"], last["step"], last["status"]) == ("Tạ Thanh Tâm", "Đã bảo vệ", "8,5 điểm")


def test_home_works_without_a_regulation(client_as, session):
    for quota in session.scalars(select(RegulationQuota)):
        session.delete(quota)
    session.flush()
    for regulation in session.scalars(select(Regulation)):
        session.delete(regulation)
    session.flush()
    notes = [card["note"] for card in client_as("gv01").get("/api/home").json()["cards"]]
    assert "trong đợt này" in notes


def bars(client, title):
    charts = client.get("/api/home").json()["charts"]
    chart = next(chart for chart in charts if chart["title"] == title)
    return {bar["label"]: bar["value"] for bar in chart["bars"]}


def test_charts_count_every_student_once(client_as):
    assert bars(client_as("bcnkhoa"), "Tiến độ của SV trong đợt") == {
        "Đang đăng ký đề tài": 9,
        "Đang làm đề cương": 8,
        "Đang làm khóa luận": 8,
        "Chờ bảo vệ": 2,
        "Đã bảo vệ": 1,
    }
    assert bars(client_as("quantri"), "Số SV theo bộ môn phụ trách đề tài") == {
        "Khoa học Máy tính": 8,
        "Hệ thống Thông tin và Mạng Truyền thông": 11,
        "Phương pháp Giảng dạy Tin học": 3,
        "Công nghệ Giáo dục": 4,
    }
    department = bars(client_as("bm01"), "Tiến độ của SV làm đề tài của bộ môn")
    assert sum(department.values()) == 8
    assert client_as("gv01").get("/api/home").json()["charts"] == []


def test_eight_deadlines_are_open(client_as):
    deadlines = client_as("sv01").get("/api/home").json()["deadlines"]
    assert len(deadlines) == 8
    assert not any(item["locked"] for item in deadlines)


def test_deadline_locks_after_its_time(client_as, at):
    client = client_as("sv01")
    due_at = client.get("/api/home").json()["deadlines"][0]["due_at"]
    at(due_at)
    assert client.get("/api/home").json()["deadlines"][0]["locked"] is False
    at(due_at.replace("23:59:00", "23:59:01"))
    assert client.get("/api/home").json()["deadlines"][0]["locked"] is True


@pytest.mark.parametrize(
    ("number", "registration", "outline", "thesis", "defence"),
    [
        (1, "Chưa đăng ký", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (2, "Chưa đăng ký", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (3, "Nháp", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (4, "Chờ GVHD chính", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (5, "Chờ Bộ môn", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (6, "Chờ BCN Khoa", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (7, "Không đồng ý", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (8, "Hoàn thành", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (9, "Hoàn thành", "Chờ GVHD chính", "Chưa nộp", "Chưa có"),
        (10, "Hoàn thành", "Chờ hội đồng", "Chưa nộp", "Chưa có"),
        (11, "Hoàn thành", "Chờ hội đồng", "Chưa nộp", "Chưa có"),
        (12, "Hoàn thành", "Hoàn thành", "Chưa nộp", "Chưa có"),
        (13, "Hoàn thành", "Hoàn thành", "Chưa quét", "Chưa có"),
        (14, "Hoàn thành", "Hoàn thành", "Chưa đạt", "Chưa có"),
        (15, "Hoàn thành", "Hoàn thành", "Đạt", "Chờ kết quả"),
        (16, "Hoàn thành", "Hoàn thành", "Đạt", "Chờ kết quả"),
        (17, "Hoàn thành", "Hoàn thành", "Đạt", "8,5 điểm"),
        (18, "Hoàn thành", "Hoàn thành", "Chưa nộp", "Chưa có"),
        (21, "Chờ GVHD phụ", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (22, "Chờ GVHD chính", "Chưa nộp", "Chưa nộp", "Chưa có"),
        (23, "Hoàn thành", "Chờ hội đồng", "Chưa nộp", "Chưa có"),
        (24, "Hoàn thành", "Chờ hội đồng", "Chưa nộp", "Chưa có"),
        (25, "Hoàn thành", "Hoàn thành", "Chưa nộp", "Chưa có"),
        (26, "Hoàn thành", "Không thông qua", "Chưa nộp", "Chưa có"),
        (27, "Hoàn thành", "Chờ hội đồng", "Chưa nộp", "Chưa có"),
        (28, "Hoàn thành", "Hoàn thành", "Chưa nộp", "Chưa có"),
        (29, "Hoàn thành", "Hoàn thành", "Chưa đạt", "Chưa có"),
        (30, "Hoàn thành", "Hoàn thành", "Chưa nộp", "Chưa có"),
    ],
)
def test_each_student_stops_at_one_step(client_as, number, registration, outline, thesis, defence):
    steps = client_as(f"sv{number:02}").get("/api/home").json()["steps"]
    assert [step["status"] for step in steps] == [registration, outline, thesis, defence]


@pytest.mark.parametrize(
    ("number", "title", "path", "due"),
    [
        (1, "Chọn đề tài khóa luận", "/topics", True),
        (3, "Gửi phiếu đăng ký đề tài", "/registration", True),
        (5, "Phiếu đăng ký đang chờ Bộ môn", "/registration", False),
        (7, "Phiếu đăng ký bị trả về", "/registration", True),
        (8, "Nộp đề cương", "/outline", True),
        (9, "Đề cương đang chờ GVHD chính", "/outline", False),
        (10, "Đề cương chờ hội đồng xét", "/outline", False),
        (25, "Nộp đề cương đã chỉnh sửa", "/outline", True),
        (26, "Nộp lại đề cương", "/outline", True),
        (27, "Đề cương chờ hội đồng xét lại", "/outline", False),
        (12, "Nộp khóa luận", "/thesis", True),
        (13, "Khóa luận chờ quét trùng lặp", "/thesis", False),
        (14, "Kết quả quét chưa đạt", "/thesis", True),
        (15, "Chờ kết quả bảo vệ", "/thesis", False),
        (17, "Bạn đã bảo vệ khóa luận", "", False),
        (28, "Nộp khóa luận", "/thesis", True),
        (29, "Đơn gia hạn đang chờ GVHD chính", "/extension", False),
        (30, "Đơn gia hạn bị trả về", "/extension", True),
    ],
)
def test_each_student_is_told_the_next_thing_to_do(client_as, number, title, path, due):
    task = client_as(f"sv{number:02}").get("/api/home").json()["task"]
    assert (task["title"], task["path"], task["due_at"] is not None) == (title, path, due)


@pytest.mark.parametrize(
    ("account", "number"),
    [("sv01", None), ("sv10", None), ("sv12", 1), ("sv18", 2), ("gv01", None)],
)
def test_home_tells_the_round_of_the_student(client_as, account, number):
    assert client_as(account).get("/api/home").json()["round"] == number


def test_deadline_of_the_task_follows_the_round(client_as, session):
    deadlines = PeriodDB(session).current().deadlines
    for account, number in (("sv12", 1), ("sv18", 2)):
        due_at = next(
            item.due_at
            for item in deadlines
            if item.name == "Nộp khóa luận" and item.round.number == number
        )
        home = client_as(account).get("/api/home").json()
        assert home["task"]["due_at"] == due_at.isoformat()


@pytest.mark.parametrize(
    ("account", "reached"), [("sv04", 0), ("sv10", 1), ("sv18", 2), ("sv15", 3)]
)
def test_steps_before_the_current_one_are_done(client_as, account, reached):
    steps = client_as(account).get("/api/home").json()["steps"]
    states = [step["state"] for step in steps]
    assert states == ["done"] * reached + ["current"] + ["next"] * (3 - reached)


def test_failed_outline_is_shown(client_as, session, ink):
    secretary, path = client_as("gv03"), minutes_path(session)
    failed = {"conclusion": "Không thông qua đề cương", "allow_resubmit": True}
    secretary.put(path, json={**RECORD, **failed})
    form = secretary.post(f"{path}/submit", json={"signature": ink}).json()
    assert client_as("sv10").get("/api/home").json()["steps"][1]["status"] == "Chờ hội đồng"
    confirm(client_as("bm02"), form["id"], ink)
    home = client_as("sv10").get("/api/home").json()
    assert (home["steps"][1]["status"], home["steps"][1]["state"]) == ("Không thông qua", "current")
    note = "Hội đồng không thông qua nhưng cho sửa và nộp lại đề cương."
    assert (home["task"]["title"], home["task"]["note"]) == ("Nộp lại đề cương", note)


def waiting(client):
    return client.get("/api/auth/me").json()["waiting"]


@pytest.mark.parametrize(
    ("account", "counts"),
    [
        ("quantri", {"/scans": 1, "/outline-councils": 2}),
        ("bcnkhoa", {"/approvals": 1}),
        ("bm01", {"/approvals": 1, "/topic-reviews": 1}),
        ("gv03", {"/outline-reviews": 1, "/outline-minutes": 1}),
        ("gv05", {"/ballots": 1}),
        ("gv04", {"/approvals": 1, "/outline-reviews": 1}),
        ("bm04", {"/outline-reviews": 2}),
        ("sv01", {}),
        ("thukykhoa", {}),
    ],
)
def test_menu_counts_what_waits(client_as, account, counts):
    assert waiting(client_as(account)) == counts


def test_menu_counts_drop_after_the_work(client_as, session, ink):
    confirm(client_as("gv01"), form_of(session, "sv04").id, ink)
    assert waiting(client_as("gv01")) == {}
    assert waiting(client_as("bm01"))["/approvals"] == 2
    [item] = waiting_of(client_as("bm02"))
    confirm(client_as("bm02"), item["id"], ink, agree=False, comment="Thiếu ý kiến.")
    assert waiting(client_as("gv03")) == {"/outline-reviews": 1, "/outline-minutes": 2}


def test_nothing_waits_when_no_period_is_open(client_as, session, at):
    at((PeriodDB(session).current().last_deadline().due_at + timedelta(seconds=1)).isoformat())
    assert waiting(client_as("bcnkhoa")) == {}
    assert client_as("bcnkhoa").get("/api/home").json()["cards"] == []


def test_departments(client_as):
    assert len(client_as("gv01").get("/api/departments").json()) == 4
