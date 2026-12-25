import pytest

from tests.test_councils import arrange, assign, create, in_days, schedule
from tests.test_outlines import outline_of

MEETINGS = "/api/meetings"
OUTLINE, GRADING = "Hội đồng thông qua đề cương", "Hội đồng chấm"


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


def meetings(client):
    return client.get(MEETINGS).json()


def brief(client):
    return [
        (item["council"], item["over"], item["duty"], [case["student"] for case in item["cases"]])
        for item in meetings(client)
    ]


def test_member_sees_the_meetings_of_their_councils(client_as):
    assert brief(client_as("bm04")) == [
        (OUTLINE, False, "Ủy viên", ["Tôn Thất Duy"]),
        (OUTLINE, True, "Chủ tịch", ["Hà Ngọc Trâm", "La Chí Bảo", "Thái Thu Ngân"]),
    ]


def test_student_sees_only_their_own_meetings(client_as, session):
    [item] = meetings(client_as("sv24"))
    council = outline_of(session, "sv24").council
    assert (item["at"], item["place"]) == (council.meets_at.isoformat(), "Phòng A101")
    assert (item["over"], item["duty"]) == (False, None)
    assert brief(client_as("sv23")) == []
    assert brief(client_as("sv15")) == [
        (GRADING, True, None, ["Dương Hồng Phúc"]),
        (OUTLINE, True, None, ["Dương Hồng Phúc"]),
    ]


def test_supervisor_sees_the_meetings_of_their_students(client_as):
    seen = brief(client_as("gv06"))
    assert seen[0] == (OUTLINE, False, None, ["Tôn Thất Duy"])
    assert (OUTLINE, True, None, ["La Chí Bảo"]) in seen
    assert (OUTLINE, True, "Ủy viên", ["Đỗ Phương Linh", "Lý Thành Long"]) in seen
    [case] = meetings(client_as("gv06"))[0]["cases"]
    assert (case["guided"], case["topic"]) == (
        True,
        "Phát hiện truy cập bất thường trên máy chủ web",
    )


def test_coming_meetings_are_first_and_the_latest_past_one_next(client_as, admin, session):
    create(admin, session, "bm04", "gv01", "gv02")
    schedule(admin, 5, in_days(1))
    items = meetings(client_as("bm04"))
    times = [item["at"] for item in items]
    assert [item["over"] for item in items] == [False, False, True]
    assert times[0] == in_days(1).isoformat() < times[1]
    assert items[0]["cases"] == []


def test_council_without_a_meeting_is_not_listed(client_as, admin, session):
    create(admin, session, "gv07", "gv01", "gv02")
    assign(admin, session, 5, "sv23")
    assert meetings(client_as("gv07")) == []
    assert meetings(client_as("sv23")) == []


def test_next_meeting_leaves_the_last_one_as_it_was(client_as, admin, session):
    [old] = meetings(client_as("sv25"))
    schedule(admin, 2, in_days(5))
    arrange(admin, session, 2, "gv01", "gv02", "gv07")
    assert meetings(client_as("sv25")) == [old]
    assert [item["over"] for item in meetings(client_as("sv27"))] == [False, True]
    assert brief(client_as("gv07")) == [(OUTLINE, False, "Ủy viên", ["Thái Thu Ngân"])]


@pytest.mark.parametrize("account", ["quantri", "bcnkhoa", "thukykhoa"])
def test_others_have_no_meetings(client_as, account):
    assert client_as(account).get(MEETINGS).status_code == 403
