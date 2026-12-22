import pytest


def cards(client):
    return {card["label"]: card["value"] for card in client.get("/api/home").json()["cards"]}


@pytest.mark.parametrize("account", ["gv01", "gv02", "bm01", "bm02", "bcnkhoa", "gv06"])
def test_each_approver_has_one_waiting_form(client_as, account):
    assert cards(client_as(account))["Mẫu chờ xác nhận"] == 1


def test_nobody_else_is_waited_for(client_as):
    assert cards(client_as("gv04"))["Mẫu chờ xác nhận"] == 0


def test_department_sees_its_waiting_topics(client_as):
    assert cards(client_as("bm01"))["Đề tài chờ duyệt"] == 1
    assert cards(client_as("bm03"))["Đề tài chờ duyệt"] == 0


def test_admin_cards(client_as):
    assert cards(client_as("quantri")) == {"Khóa luận chưa quét": 1, "SV của đợt khóa luận": 18}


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
        (10, "Hoàn thành", "Hoàn thành", "Chưa nộp", "Chưa có"),
        (11, "Hoàn thành", "Hoàn thành", "Chưa nộp", "Chưa có"),
        (12, "Hoàn thành", "Hoàn thành", "Chưa nộp", "Chưa có"),
        (13, "Hoàn thành", "Hoàn thành", "Chưa quét", "Chưa có"),
        (14, "Hoàn thành", "Hoàn thành", "Chưa đạt", "Chưa có"),
        (15, "Hoàn thành", "Hoàn thành", "Đạt", "Chưa có"),
        (16, "Hoàn thành", "Hoàn thành", "Đạt", "Chưa có"),
        (17, "Hoàn thành", "Hoàn thành", "Đạt", "8,5 điểm"),
        (18, "Hoàn thành", "Hoàn thành", "Chưa nộp", "Chưa có"),
    ],
)
def test_each_student_stops_at_one_step(client_as, number, registration, outline, thesis, defence):
    steps = client_as(f"sv{number:02}").get("/api/home").json()["steps"]
    assert [step["status"] for step in steps] == [registration, outline, thesis, defence]


def test_departments(client_as):
    assert len(client_as("gv01").get("/api/departments").json()) == 4
