from datetime import timedelta

import pytest
from sqlalchemy import select

from app.business.clock import now
from app.business.log import ActivityLog, Email
from app.business.status import UserStatus
from app.data.period import PeriodDB
from app.data.user import UserDB
from tests.test_forms import confirm, waiting_of
from tests.test_outlines import RECORD, minutes_path, outline_of
from tests.test_topics import refused

COUNCILS = "/api/outline-councils"
CHAIR, SECRETARY, MEMBER = "Chủ tịch", "Thư ký", "Ủy viên"
MET = "Hội đồng đã họp nên không gỡ được đề cương."


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


def user_of(session, account):
    return UserDB(session).read_by_email(f"{account}@fit.test")


def seats(session, *accounts):
    duties = [CHAIR, SECRETARY, *[MEMBER] * (len(accounts) - 2)]
    return [
        {"lecturer_id": user_of(session, account).id, "duty": duty}
        for account, duty in zip(accounts, duties, strict=True)
    ]


def council_of(admin, number):
    return next(item for item in admin.get(COUNCILS).json() if item["number"] == number)


def path_of(admin, number, *parts):
    return "/".join([COUNCILS, str(council_of(admin, number)["id"]), *parts])


def create(admin, session, *accounts):
    return admin.post(COUNCILS, json={"members": seats(session, *accounts)})


def arrange(admin, session, number, *accounts):
    body = {"members": seats(session, *accounts)}
    return admin.put(path_of(admin, number, "members"), json=body)


def schedule(admin, number, at, place="Phòng C301"):
    body = {"meets_at": at.isoformat() if at else None, "place": place}
    return admin.put(path_of(admin, number, "meeting"), json=body)


def assign(admin, session, number, *students):
    ids = [outline_of(session, student).id for student in students]
    return admin.post(path_of(admin, number, "outlines"), json={"outline_ids": ids})


def release(admin, session, number, student):
    return admin.delete(path_of(admin, number, "outlines", str(outline_of(session, student).id)))


def in_days(days):
    return (now() + timedelta(days=days)).replace(hour=14, minute=0, second=0)


def show(at):
    return f"{at:%H:%M %d/%m/%Y}"


def emails(session):
    return session.scalars(select(Email).order_by(Email.id)).all()


def receivers(session):
    return sorted(email.recipient.email.split("@")[0] for email in emails(session))


def test_councils_of_the_period(admin):
    first, second, third, fourth = admin.get(COUNCILS).json()
    assert [(item["met"], item["outlines"]) for item in (first, second, third, fourth)] == [
        (True, 7),
        (True, 3),
        (True, 2),
        (False, 1),
    ]
    assert [(item["name"], item["duty"]) for item in second["members"]] == [
        ("Cao Nhật Minh", CHAIR),
        ("Đặng Ngọc Lan", SECRETARY),
        ("Trịnh Thị Hồng Vân", MEMBER),
    ]
    assert [item["unscheduled"] for item in (first, second, third, fourth)] == [0, 1, 0, 0]


def test_new_council_is_saved(admin, session, client_as):
    council = create(admin, session, "gv01", "gv07", "gv02", "bm01")
    assert (council.status_code, council.json()["number"]) == (201, 5)
    saved = admin.get(path_of(admin, 5)).json()
    assert [(item["name"], item["duty"]) for item in saved["members"]] == [
        ("Trần Quốc Bảo", CHAIR),
        ("Lâm Thế Vinh", SECRETARY),
        ("Nguyễn Thị Mai Anh", MEMBER),
        ("Lý Gia Khánh", MEMBER),
    ]
    assert (saved["meets_at"], saved["place"], saved["met"], saved["rows"]) == (None,) * 2 + (
        False,
        [],
    )
    assert emails(session) == []
    assert client_as("gv07").get("/api/auth/me").json()["duties"]["outline_secretary"] is True


@pytest.mark.parametrize(
    ("accounts", "duties", "message"),
    [
        (
            ("gv01", "gv02", "gv01"),
            (CHAIR, SECRETARY, MEMBER),
            "Mỗi GV chỉ được chọn một lần trong một hội đồng.",
        ),
        (
            ("gv01", "gv02", "gv03"),
            (CHAIR, CHAIR, SECRETARY),
            "Hội đồng phải có đúng một Chủ tịch và một Thư ký.",
        ),
        (
            ("gv01", "gv02", "gv03"),
            (CHAIR, MEMBER, MEMBER),
            "Hội đồng phải có đúng một Chủ tịch và một Thư ký.",
        ),
        (
            ("gv01", "gv02", "gv03", "gv04"),
            (CHAIR, SECRETARY, SECRETARY, MEMBER),
            "Hội đồng phải có đúng một Chủ tịch và một Thư ký.",
        ),
        ((), (), "Hội đồng phải có đúng một Chủ tịch và một Thư ký."),
        (("gv01", "gv02"), (CHAIR, SECRETARY), "Hội đồng phải có ít nhất ba thành viên."),
    ],
)
def test_wrong_seats_are_refused(admin, session, accounts, duties, message):
    members = [
        {"lecturer_id": user_of(session, account).id, "duty": duty}
        for account, duty in zip(accounts, duties, strict=True)
    ]
    refused(admin.post(COUNCILS, json={"members": members}), 422, message)
    refused(admin.put(path_of(admin, 4, "members"), json={"members": members}), 422, message)
    assert len(admin.get(COUNCILS).json()) == 4


def test_only_working_lecturers_are_seated(admin, session):
    message = "GV này không còn dùng hệ thống nên không chọn được."
    user_of(session, "gv07").status = UserStatus.LOCKED
    session.flush()
    refused(create(admin, session, "gv01", "gv02", "gv07"), 422, message)
    members = seats(session, "gv01", "gv02", "sv01")
    refused(admin.post(COUNCILS, json={"members": members}), 404, "Không tìm thấy GV.")
    wrong = [*seats(session, "gv01", "gv02"), {"lecturer_id": 1, "duty": "Ủy viên phản biện"}]
    assert admin.post(COUNCILS, json={"members": wrong}).status_code == 422


def test_locked_member_may_stay(admin, session):
    user_of(session, "bm04").status = UserStatus.LOCKED
    session.flush()
    assert arrange(admin, session, 4, "bm03", "gv01", "bm04").status_code == 200


def test_member_is_replaced_before_the_meeting(admin, session, client_as):
    outline = f"/api/forms/{outline_of(session, 'sv24').id}"
    assert client_as("bm04").get(outline).status_code == 200
    changed = arrange(admin, session, 4, "gv05", "bm03", "gv01").json()
    assert [(item["name"], item["duty"]) for item in changed["members"]] == [
        ("Bùi Đức Trí", CHAIR),
        ("Trịnh Thị Hồng Vân", SECRETARY),
        ("Trần Quốc Bảo", MEMBER),
    ]
    assert client_as("bm04").get(outline).status_code == 403
    assert client_as("gv01").get(outline).status_code == 200
    log = session.scalars(select(ActivityLog)).one()
    assert (log.action, log.user.email) == ("Đổi thành viên hội đồng", "quantri@fit.test")
    assert log.content == (
        "Hội đồng thông qua đề cương 4, năm học 2026 – 2027: từ Chủ tịch Trịnh Thị Hồng Vân, "
        "Thư ký Bùi Đức Trí, Ủy viên Cao Nhật Minh thành Chủ tịch Bùi Đức Trí, "
        "Thư ký Trịnh Thị Hồng Vân, Ủy viên Trần Quốc Bảo"
    )
    [email] = emails(session)
    assert (email.recipient.email, email.subject) == (
        "gv01@fit.test",
        "Lịch họp hội đồng thông qua đề cương",
    )
    assert "Bạn là Ủy viên của hội đồng." in email.body


def test_saving_the_same_seats_leaves_no_trace(admin, session):
    assert arrange(admin, session, 4, "bm03", "gv05", "bm04").status_code == 200
    assert session.scalars(select(ActivityLog)).all() == []
    assert emails(session) == []


def test_council_without_a_meeting_is_changed_quietly(admin, session):
    create(admin, session, "gv01", "gv02", "gv03")
    assert arrange(admin, session, 5, "gv01", "gv02", "gv04").status_code == 200
    assert emails(session) == []
    assert len(session.scalars(select(ActivityLog)).all()) == 1


def test_members_are_fixed_once_the_council_has_met(admin, session, at):
    message = "Hội đồng đã họp nên không sửa được thành viên."
    refused(arrange(admin, session, 3, "bm02", "gv03", "gv01"), 409, message)
    meets_at = council_of(admin, 4)["meets_at"]
    at(meets_at)
    refused(arrange(admin, session, 4, "bm03", "gv05", "gv01"), 409, message)


@pytest.mark.parametrize("account", ["bcnkhoa", "thukykhoa", "gv03", "bm01", "sv01"])
def test_only_the_admin_manages_councils(client_as, admin, session, account):
    client, path = client_as(account), path_of(admin, 4)
    outline_id = outline_of(session, "sv24").id
    body = {"members": seats(session, "gv01", "gv02", "gv03")}
    replies = [
        client.get(COUNCILS),
        client.post(COUNCILS, json=body),
        client.get(path),
        client.put(f"{path}/members", json=body),
        client.put(f"{path}/meeting", json={"place": "A"}),
        client.post(f"{path}/outlines", json={"outline_ids": [outline_id]}),
        client.delete(f"{path}/outlines/{outline_id}"),
        client.get("/api/outlines"),
    ]
    assert [reply.status_code for reply in replies] == [403] * 8


def test_missing_council(admin):
    reply = admin.get(f"{COUNCILS}/999999")
    refused(reply, 404, "Không tìm thấy hội đồng thông qua đề cương.")


def test_councils_of_an_ended_period_are_fixed(admin, session, at):
    path, outline_id = path_of(admin, 4), outline_of(session, "sv24").id
    at((PeriodDB(session).current().last_deadline().due_at + timedelta(seconds=1)).isoformat())
    message = "Đợt khóa luận đã kết thúc nên không sửa được."
    body = {"members": seats(session, "gv01", "gv02", "gv03")}
    refused(admin.put(f"{path}/members", json=body), 409, message)
    meeting = {"meets_at": in_days(1).isoformat(), "place": "Phòng A101"}
    refused(admin.put(f"{path}/meeting", json=meeting), 409, message)
    refused(admin.post(f"{path}/outlines", json={"outline_ids": [outline_id]}), 409, message)
    refused(admin.delete(f"{path}/outlines/{outline_id}"), 409, message)


def test_every_sent_outline_is_listed(admin, session):
    rows = {row["code"][-2:]: row for row in admin.get("/api/outlines").json()}
    assert sorted(rows) == ["09", *map(str, range(10, 19)), *map(str, range(23, 28))]
    stages = {
        code: rows[code]["stage"] for code in ("09", "10", "12", "23", "24", "25", "26", "27")
    }
    assert stages == {
        "09": "Chờ GVHD chính",
        "10": "Chờ hội đồng",
        "12": "Thông qua",
        "23": "Chưa có hội đồng",
        "24": "Chờ hội đồng",
        "25": "Phải chỉnh sửa",
        "26": "Không thông qua",
        "27": "Chờ lịch họp",
    }
    assert [code for code, row in rows.items() if row["assignable"]] == ["23"]
    assert [code for code, row in rows.items() if row["releasable"]] == ["24", "27"]
    assert (rows["24"]["council"], rows["24"]["guides"]) == (4, ["Hoàng Kim Yến"])
    assert (rows["27"]["hearing"], rows["27"]["meets_at"]) == (2, None)


def test_approved_outline_joins_a_council(admin, session, client_as):
    path = f"/api/forms/{outline_of(session, 'sv23').id}"
    assert client_as("bm04").get(path).status_code == 403
    council = assign(admin, session, 4, "sv23").json()
    assert [row["student"] for row in council["rows"]] == ["Kiều Minh Anh", "Tôn Thất Duy"]
    assert client_as("bm04").get(path).status_code == 200
    assert client_as("bm04").get(f"{path}/files/docx").status_code == 200
    assert receivers(session) == ["gv06", "sv23"]
    meets_at = outline_of(session, "sv23").council.meets_at
    for email in emails(session):
        assert email.subject == "Lịch họp hội đồng thông qua đề cương"
        assert f"họp lúc {show(meets_at)}, Phòng A101." in email.body
        assert "/meetings" in email.body
    texts = [email.body for email in emails(session)]
    assert any("Hội đồng xét đề cương của bạn." in text for text in texts)
    assert any("của SV bạn hướng dẫn: Kiều Minh Anh." in text for text in texts)


def test_outline_joins_a_council_without_a_meeting(admin, session):
    create(admin, session, "gv01", "gv02", "gv03")
    assert assign(admin, session, 5, "sv23").json()["unscheduled"] == 1
    assert emails(session) == []


def test_unapproved_or_taken_outlines_are_refused_together(admin, session):
    message = "Đề cương của Ngô Tuấn Kiệt chưa được BCN Khoa đồng ý nên không gán được."
    refused(assign(admin, session, 4, "sv09"), 409, message)
    refused(assign(admin, session, 4, "sv23", "sv09"), 409, message)
    message = "Đề cương của Tôn Thất Duy đã thuộc một hội đồng."
    refused(assign(admin, session, 4, "sv24"), 409, message)
    refused(assign(admin, session, 3, "sv23", "sv24"), 409, message)
    assert outline_of(session, "sv23").council is None
    assert emails(session) == []


def test_outline_of_another_period_is_refused(admin, session):
    outline = outline_of(session, "sv23")
    council_id = council_of(admin, 4)["id"]
    outline.enrollment.period = PeriodDB(session).read_list(ended=True)[0]
    session.flush()
    reply = admin.post(f"{COUNCILS}/{council_id}/outlines", json={"outline_ids": [outline.id]})
    message = "Đề cương của Kiều Minh Anh không thuộc đợt khóa luận của hội đồng."
    refused(reply, 409, message)


def test_nothing_chosen_is_refused(admin):
    reply = admin.post(path_of(admin, 4, "outlines"), json={"outline_ids": []})
    refused(reply, 422, "Hãy chọn ít nhất một đề cương.")


def test_missing_outline_is_refused(admin):
    reply = admin.post(path_of(admin, 4, "outlines"), json={"outline_ids": [999999]})
    refused(reply, 404, "Không tìm thấy đề cương.")


def test_outline_is_moved_before_the_meeting(admin, session, client_as):
    path = f"/api/forms/{outline_of(session, 'sv24').id}"
    assert release(admin, session, 4, "sv24").json()["rows"] == []
    assert client_as("bm04").get(path).status_code == 403
    assert client_as("bm04").get("/api/outlines/reviews").json()[0]["student"] != "Tôn Thất Duy"
    create(admin, session, "gv01", "gv02", "gv07")
    assert assign(admin, session, 5, "sv24").status_code == 200
    assert client_as("gv07").get(path).status_code == 200


def test_outline_stays_once_the_council_has_met(admin, session, at):
    refused(release(admin, session, 3, "sv10"), 409, MET)
    refused(release(admin, session, 2, "sv25"), 409, MET)
    at(council_of(admin, 4)["meets_at"])
    refused(release(admin, session, 4, "sv24"), 409, MET)
    refused(release(admin, session, 3, "sv24"), 409, "Đề cương này không thuộc hội đồng.")


def test_outline_joins_a_council_that_has_met_for_good(admin, session):
    assert assign(admin, session, 3, "sv23").status_code == 200
    assert emails(session) == []
    refused(release(admin, session, 3, "sv23"), 409, MET)


def test_outline_stays_once_its_minutes_are_sent(admin, session, client_as, ink):
    secretary, path = client_as("gv05"), minutes_path(session, "sv24")
    secretary.put(path, json=RECORD)
    assert secretary.post(f"{path}/submit", json={"signature": ink}).status_code == 200
    refused(release(admin, session, 4, "sv24"), 409, MET)


def test_resubmitted_outline_may_leave_until_the_next_meeting(admin, session, at):
    assert release(admin, session, 2, "sv27").status_code == 200
    assert assign(admin, session, 2, "sv27").status_code == 200
    schedule(admin, 2, in_days(5))
    at(in_days(5).isoformat())
    refused(release(admin, session, 2, "sv27"), 409, MET)


def test_new_council_works_up_to_its_conclusion(admin, session, client_as, ink):
    create(admin, session, "gv01", "gv02", "gv07")
    assign(admin, session, 5, "sv23")
    schedule(admin, 5, in_days(-1))
    secretary, path = client_as("gv02"), minutes_path(session, "sv23")
    secretary.put(path, json=RECORD)
    form = secretary.post(f"{path}/submit", json={"signature": ink}).json()
    assert [item["name"] for item in form["content"]["members"]] == [
        "Trần Quốc Bảo",
        "Nguyễn Thị Mai Anh",
        "Lâm Thế Vinh",
    ]
    assert confirm(client_as("gv01"), form["id"], ink).json()["status"] == "Hoàn thành"
    assert outline_of(session, "sv23").enrollment.round.number == 1


def test_first_meeting_is_announced_to_everyone(admin, session):
    create(admin, session, "gv01", "gv02", "gv07")
    assign(admin, session, 5, "sv23")
    council = schedule(admin, 5, in_days(4), "  Phòng   C301 ").json()
    assert (council["meets_at"], council["place"]) == (in_days(4).isoformat(), "Phòng C301")
    assert receivers(session) == ["gv01", "gv02", "gv06", "gv07", "sv23"]
    assert {email.subject for email in emails(session)} == {"Lịch họp hội đồng thông qua đề cương"}
    body = next(email.body for email in emails(session) if "gv07" in email.recipient.email)
    news = f"Hội đồng thông qua đề cương họp lúc {show(in_days(4))}, Phòng C301."
    assert f"{news} Bạn là Ủy viên của hội đồng." in body


def test_changed_meeting_names_the_old_one(admin, session):
    old = outline_of(session, "sv24").council.meets_at
    schedule(admin, 4, in_days(6))
    assert receivers(session) == ["bm03", "bm04", "gv05", "gv06", "sv24"]
    for email in emails(session):
        assert email.subject == "Đổi lịch họp hội đồng thông qua đề cương"
        assert f"từ {show(old)}, Phòng A101 thành {show(in_days(6))}, Phòng C301." in email.body
    schedule(admin, 4, in_days(6))
    assert len(emails(session)) == 5
    schedule(admin, 4, in_days(6), "Phòng C302")
    assert len(emails(session)) == 10


def test_person_with_two_parts_gets_one_email(admin, session):
    arrange(admin, session, 4, "bm03", "gv05", "gv06")
    before = len(emails(session))
    schedule(admin, 4, in_days(6))
    bodies = [
        email.body for email in emails(session)[before:] if email.recipient.name == "Hoàng Kim Yến"
    ]
    assert len(bodies) == 1
    assert "Bạn là Ủy viên của hội đồng. Hội đồng xét đề cương của SV bạn hướng dẫn" in bodies[0]


def test_meeting_needs_a_time_and_a_place(admin):
    refused(schedule(admin, 4, None), 422, "Hãy nhập thời gian họp.")
    refused(schedule(admin, 4, in_days(1), "  "), 422, "Hãy nhập địa điểm họp.")
    long = "Địa điểm họp dài tối đa 255 ký tự."
    refused(schedule(admin, 4, in_days(1), "a" * 256), 422, long)


def test_past_meeting_is_recorded_without_an_email(admin, session):
    assert schedule(admin, 4, in_days(-2)).json()["met"] is True
    assert emails(session) == []


def test_next_meeting_calls_only_those_still_waiting(admin, session):
    schedule(admin, 2, in_days(5))
    assert receivers(session) == ["bm03", "bm04", "gv03", "gv04", "sv27"]
    assert {email.subject for email in emails(session)} == {"Lịch họp hội đồng thông qua đề cương"}
    assert arrange(admin, session, 2, "bm04", "gv04", "gv07").status_code == 200


def test_next_meeting_waits_for_the_minutes_of_the_last_one(admin, session, client_as, ink):
    message = "Biên bản của Lý Thành Long chưa được Chủ tịch đồng ý nên chưa đặt được buổi họp mới."
    refused(schedule(admin, 3, in_days(5)), 409, message)
    assert schedule(admin, 3, in_days(-1), "Phòng A102").status_code == 200
    [item] = waiting_of(client_as("bm02"))
    confirm(client_as("bm02"), item["id"], ink)
    assert schedule(admin, 3, in_days(5)).status_code == 200


def test_done_minutes_keep_their_own_meeting(admin, session, client_as):
    minutes = outline_of(session, "sv25").minutes[0]
    before = client_as("gv04").get(f"/api/forms/{minutes.id}").json()
    schedule(admin, 2, in_days(5))
    arrange(admin, session, 2, "gv01", "gv02", "gv07")
    after = client_as("gv04").get(f"/api/forms/{minutes.id}").json()
    assert after["content"]["meets_at"] == before["content"]["meets_at"]
    assert after["content"]["members"] == before["content"]["members"]
    assert client_as("gv03").get(f"/api/forms/{minutes.id}").json()["content"]["place"] == (
        "Phòng A101"
    )


def test_two_councils_never_share_an_outline(race):
    with race.sessions() as session:
        outline_id = outline_of(session, "sv23").id
    admin = race.sign_in("quantri")
    paths = [path_of(admin, number, "outlines") for number in (3, 4)]
    lock = f'SELECT 1 FROM "Mẫu" WHERE "mã mẫu" = {outline_id} FOR UPDATE'
    replies = race.collide(
        lock,
        lambda: admin.post(paths[0], json={"outline_ids": [outline_id]}),
        lambda: admin.post(paths[1], json={"outline_ids": [outline_id]}),
    )
    assert sorted(reply.status_code for reply in replies) == [200, 409]


def test_two_changes_never_leave_two_chairs(race):
    admin = race.sign_in("quantri")
    council = council_of(admin, 4)
    path = f"{COUNCILS}/{council['id']}/members"
    with race.sessions() as session:
        bodies = [{"members": seats(session, chair, "gv05", "bm04")} for chair in ("gv01", "gv02")]
    lock = f'SELECT 1 FROM "Hội đồng" WHERE "mã hội đồng" = {council["id"]} FOR UPDATE'
    replies = race.collide(lock, *[lambda body=body: admin.put(path, json=body) for body in bodies])
    assert [reply.status_code for reply in replies] == [200, 200]
    duties = [item["duty"] for item in council_of(admin, 4)["members"]]
    assert duties == [CHAIR, SECRETARY, MEMBER]
