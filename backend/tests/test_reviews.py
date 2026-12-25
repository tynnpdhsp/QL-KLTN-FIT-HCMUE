from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.business.log import ActivityLog, Email
from app.business.review import OutlineReview
from app.business.status import FormStatus
from app.data.period import PeriodDB
from tests.test_councils import arrange, assign, create, in_days, release, schedule
from tests.test_forms import confirm, waiting_of
from tests.test_outlines import CHANGES, RECORD, minutes_path, outline_of, words
from tests.test_topics import refused

OPINION = {
    "remarks": [f"Nhận xét mục 1.{number} & <ghi chú>." for number in range(1, 9)],
    "other": "Nên bổ sung tài liệu.\nTrình bày rõ hơn.",
    "title_opinion": "Giữ nguyên tên đề tài.",
    "conclusion": CHANGES,
}
CLOSED = "Chủ tịch đã đồng ý biên bản nên không sửa được phiếu nhận xét."


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


def path_of(session, student="sv10"):
    return f"/api/outlines/{outline_of(session, student).id}/review"


def sign(client, session, ink, student="sv10", **changes):
    body = {**OPINION, "signature": ink, **changes}
    return client.post(f"{path_of(session, student)}/sign", json=body)


def conclude(client_as, session, ink, student="sv10", **changes):
    secretary, path = client_as("gv03"), minutes_path(session, student)
    secretary.put(path, json={**RECORD, **changes})
    form = secretary.post(f"{path}/submit", json={"signature": ink}).json()
    return confirm(client_as("bm02"), form["id"], ink).json()


def hearings(client, student_form="/api/outlines/mine"):
    return client.get(student_form).json()["content"]["hearings"]


def test_member_sees_the_outlines_of_their_councils(client_as):
    rows = client_as("gv03").get("/api/outlines/reviews").json()
    assert [(row["student"], row["stage"], row["review"]) for row in rows] == [
        ("Đỗ Phương Linh", "Chờ hội đồng", None),
        ("Lý Thành Long", "Chờ hội đồng", "Hoàn thành"),
    ]
    rows = client_as("bm04").get("/api/outlines/reviews").json()
    assert [(row["student"], row["hearing"], row["review"]) for row in rows] == [
        ("Tôn Thất Duy", 1, None),
        ("Hà Ngọc Trâm", 1, "Hoàn thành"),
        ("La Chí Bảo", 1, "Hoàn thành"),
        ("Thái Thu Ngân", 2, None),
    ]


def test_blank_review_names_the_reviewer(client_as, session):
    form = client_as("gv03").get(path_of(session)).json()
    assert (form["id"], form["kind"], form["code"], form["status"], form["levels"]) == (
        None,
        "outline_review",
        "Mẫu 2.2",
        "Nháp",
        [],
    )
    content = form["content"]
    assert content["reviewer"]["name"] == "ThS. Võ Thành Đạt"
    assert content["reviewer"]["workplace"].startswith("Khoa Công nghệ Thông tin")
    assert (content["remarks"], content["conclusion"], content["open"]) == ([""] * 8, None, True)
    assert [item["name"] for item in content["hearings"][0]["missing"]] == ["Võ Thành Đạt"]
    query = select(func.count(OutlineReview.id)).where(
        OutlineReview.outline_id == outline_of(session, "sv10").id
    )
    assert session.scalar(query) == 2


def test_rank_of_a_professor(client_as, admin, session):
    arrange(admin, session, 4, "gv01", "gv05", "bm04")
    form = client_as("gv01").get(path_of(session, "sv24")).json()
    assert form["content"]["reviewer"]["name"] == "PGS.TS. Trần Quốc Bảo"


def test_draft_is_seen_only_by_its_writer(client_as, session):
    writer = client_as("gv03")
    draft = {"remarks": ["Phù hợp."], "other": "", "title_opinion": "", "conclusion": None}
    form = writer.put(path_of(session), json=draft).json()
    assert (form["status"], form["content"]["remarks"]) == ("Nháp", ["Phù hợp."] + [""] * 7)
    assert writer.get(path_of(session)).json()["id"] == form["id"]
    for account in ("bm02", "gv06", "gv01", "quantri", "sv10"):
        assert client_as(account).get(f"/api/forms/{form['id']}").status_code == 403
    [hearing] = client_as("gv06").get(path_of(session)).json()["content"]["hearings"]
    assert "Võ Thành Đạt" not in [item["name"] for item in hearing["reviews"]]


@pytest.mark.parametrize(
    "gap",
    [
        {"remarks": [*OPINION["remarks"][:7], "  "]},
        {"remarks": OPINION["remarks"][:7]},
        {"title_opinion": " "},
        {"conclusion": None},
    ],
)
def test_signing_needs_every_part(client_as, session, ink, gap):
    message = "Hãy nhập đủ các mục của phiếu nhận xét."
    refused(sign(client_as("gv03"), session, ink, **gap), 422, message)
    assert client_as("gv03").get(path_of(session)).json()["id"] is None


def test_signing_needs_a_signature(client_as, session):
    refused(sign(client_as("gv03"), session, None), 422, "Hãy ký trước khi gửi.")
    message = "Ảnh chữ ký không hợp lệ. Hãy ký lại."
    refused(sign(client_as("gv03"), session, "data:image/png;base64,AAAA"), 422, message)


def test_signed_review_is_printed_and_shared(client_as, session, ink):
    form = sign(client_as("gv03"), session, ink, other="").json()
    assert (form["status"], form["signature"]) == ("Hoàn thành", ink)
    assert form["files"] == [{"key": "completed", "name": "Mau_2_2_49.01.104.910.docx"}]
    log = session.scalars(select(ActivityLog)).one()
    assert (log.action, log.content) == (
        "Ký mẫu",
        "Mẫu 2.2. Phiếu nhận xét đề cương của Đỗ Phương Linh",
    )
    path = f"/api/forms/{form['id']}"
    for account in ("bm02", "gv06", "gv01", "quantri"):
        assert client_as(account).get(path).json()["content"]["conclusion"] == CHANGES
    for account in ("sv10", "sv11", "bm01", "bcnkhoa", "gv05"):
        assert client_as(account).get(path).status_code == 403
        assert client_as(account).get(f"{path}/files/completed").status_code == 403
    document, text = words(client_as("gv06").get(f"{path}/files/completed").content)
    for part in (*OPINION["remarks"], "Đỗ Phương Linh", "ThS. Võ Thành Đạt", "Trần Quốc Bảo"):
        assert part in text
    ticked = [item.text.strip() for item in document.paragraphs if 'w:char="F0FE"' in item._p.xml]
    assert (ticked, len(document.inline_shapes)) == ([CHANGES], 1)
    assert session.scalars(select(Email)).all() == []


def test_signed_review_is_changed_and_signed_again(client_as, session, ink):
    writer, path = client_as("gv03"), path_of(session)
    first = sign(writer, session, ink).json()
    refused(writer.put(path, json=OPINION), 409, "Phiếu đã ký. Bạn sửa rồi ký lại.")
    changed = {"title_opinion": "Rút gọn tên đề tài.", "conclusion": "Thông qua đề cương"}
    again = sign(writer, session, ink, **changed).json()
    assert (again["id"], again["content"]["title_opinion"]) == (first["id"], "Rút gọn tên đề tài.")
    _, text = words(writer.get(f"/api/forms/{first['id']}/files/completed").content)
    assert "Rút gọn tên đề tài." in text and "Giữ nguyên tên đề tài." not in text
    query = select(func.count(OutlineReview.id)).where(
        OutlineReview.outline_id == outline_of(session, "sv10").id
    )
    assert session.scalar(query) == 3


def test_failed_change_keeps_the_signed_review(client_as, session, ink):
    writer = client_as("gv03")
    form = sign(writer, session, ink).json()
    refused(sign(writer, session, None, title_opinion="Khác."), 422, "Hãy ký trước khi gửi.")
    kept = writer.get(f"/api/forms/{form['id']}").json()
    assert (kept["status"], kept["content"]["title_opinion"]) == (
        "Hoàn thành",
        "Giữ nguyên tên đề tài.",
    )


@pytest.mark.parametrize("account", ["gv01", "gv05", "bm01", "quantri", "sv10"])
def test_only_members_write_reviews(client_as, session, ink, account):
    client = client_as(account)
    assert client.get(path_of(session)).status_code == 403
    assert client.put(path_of(session), json=OPINION).status_code == 403
    assert sign(client, session, ink).status_code == 403


def test_student_reads_the_records_after_the_chair_agrees(client_as, session, ink):
    review = sign(client_as("gv03"), session, ink).json()
    secretary, path = client_as("gv03"), minutes_path(session)
    secretary.put(path, json=RECORD)
    minutes = secretary.post(f"{path}/submit", json={"signature": ink}).json()
    student = client_as("sv10")
    assert hearings(student) == []
    for form in (review, minutes):
        assert student.get(f"/api/forms/{form['id']}").status_code == 403

    confirm(client_as("bm02"), minutes["id"], ink)
    [hearing] = hearings(student)
    assert (hearing["minutes"]["id"], hearing["minutes"]["conclusion"]) == (
        minutes["id"],
        "Thông qua đề cương",
    )
    assert [(item["name"], item["duty"]) for item in hearing["reviews"]] == [
        ("Phan Văn Lộc", "Chủ tịch"),
        ("Võ Thành Đạt", "Thư ký"),
        ("Hoàng Kim Yến", "Ủy viên"),
    ]
    for form in (review, minutes):
        assert student.get(f"/api/forms/{form['id']}").status_code == 200
        assert student.get(f"/api/forms/{form['id']}/files/completed").status_code == 200
        assert client_as("sv11").get(f"/api/forms/{form['id']}").status_code == 403


def test_review_is_closed_when_the_chair_agrees(client_as, session, ink):
    sign(client_as("gv03"), session, ink)
    conclude(client_as, session, ink)
    refused(sign(client_as("gv03"), session, ink), 409, CLOSED)
    refused(client_as("gv03").put(path_of(session), json=OPINION), 409, CLOSED)
    assert client_as("gv03").get(path_of(session)).json()["content"]["open"] is False


def test_late_member_has_no_review(client_as, session, ink):
    conclude(client_as, session, ink)
    refused(sign(client_as("gv03"), session, ink), 409, CLOSED)
    form = client_as("gv03").get(path_of(session)).json()
    assert (form["id"], form["content"]["open"]) == (None, False)


def test_review_waits_while_the_minutes_are_returned(client_as, session, ink):
    [item] = waiting_of(client_as("bm02"))
    confirm(client_as("bm02"), item["id"], ink, agree=False, comment="Thiếu câu hỏi.")
    assert sign(client_as("gv03"), session, ink, "sv11").status_code == 200


def test_review_of_a_replaced_member_is_set_aside(client_as, admin, session, ink):
    review = sign(client_as("bm04"), session, ink, "sv24").json()
    path = f"/api/forms/{review['id']}"
    assert client_as("gv05").get(path).status_code == 200
    arrange(admin, session, 4, "bm03", "gv05", "gv01")
    assert client_as("gv05").get(path).status_code == 403
    assert client_as("gv06").get(path).status_code == 403
    assert client_as("quantri").get(path).status_code == 200
    assert client_as("bm04").get(path).status_code == 200
    [hearing] = client_as("gv05").get(path_of(session, "sv24")).json()["content"]["hearings"]
    assert [item["name"] for item in hearing["reviews"]] == ["Bùi Đức Trí"]


def test_reviews_stay_with_the_council_that_wrote_them(client_as, admin, session, ink):
    old = sign(client_as("bm04"), session, ink, "sv24").json()["id"]
    release(admin, session, 4, "sv24")
    create(admin, session, "gv01", "gv02", "gv07")
    assign(admin, session, 5, "sv24")
    assert client_as("gv07").get(f"/api/forms/{old}").status_code == 403
    [hearing] = client_as("gv07").get(path_of(session, "sv24")).json()["content"]["hearings"]
    assert (hearing["reviews"], len(hearing["missing"])) == ([], 3)

    release(admin, session, 5, "sv24")
    assign(admin, session, 4, "sv24")
    assert client_as("bm04").get(path_of(session, "sv24")).json()["id"] == old


def test_signed_review_keeps_what_it_said(client_as, session, ink):
    form = sign(client_as("gv03"), session, ink).json()
    outline = outline_of(session, "sv10")
    outline.chosen_topic.title = "Tên đề tài khác"
    reviewer = session.get(OutlineReview, form["id"]).author
    reviewer.degree = "Tiến sĩ"
    session.flush()
    kept = client_as("gv06").get(f"/api/forms/{form['id']}").json()
    assert kept["topic"]["title"] == "Nhận dạng khuôn mặt để điểm danh lớp học"
    assert kept["content"]["reviewer"]["name"] == "ThS. Võ Thành Đạt"


def test_review_passes_no_level(client_as, session, ink):
    form = sign(client_as("gv03"), session, ink).json()
    message = "Mẫu này không qua cấp xác nhận nào."
    refused(confirm(client_as("bm02"), form["id"], ink), 409, message)
    refused(client_as("gv03").post(f"/api/forms/{form['id']}/withdraw"), 409, message)
    assert (form["can_approve"], form["can_withdraw"]) == (False, False)


def test_reviews_of_an_ended_period_are_read_only(client_as, session, ink, at):
    path, writer = path_of(session), client_as("gv03")
    at((PeriodDB(session).current().last_deadline().due_at + timedelta(seconds=1)).isoformat())
    message = "Đợt khóa luận đã kết thúc nên không sửa được."
    refused(writer.post(f"{path}/sign", json={**OPINION, "signature": ink}), 409, message)
    refused(writer.put(path, json=OPINION), 409, message)
    assert writer.get(path).json()["content"]["open"] is False


def test_review_waits_for_the_meeting_of_nobody(client_as, admin, session, ink):
    create(admin, session, "gv01", "gv02", "gv07")
    assign(admin, session, 5, "sv23")
    assert sign(client_as("gv07"), session, ink, "sv23").status_code == 200
    schedule(admin, 5, in_days(1))
    [hearing] = client_as("gv01").get(path_of(session, "sv23")).json()["content"]["hearings"]
    assert [item["name"] for item in hearing["reviews"]] == ["Lâm Thế Vinh"]


def test_review_signed_twice_at_once_stays_single(race, ink):
    with race.sessions() as session:
        path, outline_id = path_of(session), outline_of(session, "sv10").id
    writer = race.sign_in("gv03")
    lock = f'SELECT 1 FROM "Mẫu" WHERE "mã mẫu" = {outline_id} FOR UPDATE'
    send = lambda: writer.post(f"{path}/sign", json={**OPINION, "signature": ink})  # noqa: E731
    assert [reply.status_code for reply in race.collide(lock, send, send)] == [200, 200]
    with race.sessions() as session:
        query = select(func.count(OutlineReview.id)).where(OutlineReview.outline_id == outline_id)
        assert session.scalar(query) == 3


def test_review_never_slips_in_after_the_chair_agrees(race, ink):
    with race.sessions() as session:
        path, outline = path_of(session, "sv11"), outline_of(session, "sv11")
        outline_id, minutes_id = outline.id, outline.minutes[0].id
    writer, chair = race.sign_in("gv03"), race.sign_in("bm02")
    lock = f'SELECT 1 FROM "Mẫu" WHERE "mã mẫu" = {outline_id} FOR UPDATE'
    changed = {**OPINION, "title_opinion": "Sửa lúc Chủ tịch đang ký.", "signature": ink}
    signed, agreed = race.collide(
        lock,
        lambda: writer.post(f"{path}/sign", json=changed),
        lambda: confirm(chair, minutes_id, ink),
    )
    assert agreed.status_code == 200 and signed.status_code in (200, 409)
    with race.sessions() as session:
        form = outline_of(session, "sv11").hearing.reviews[1]
        kept = form.title_opinion == "Sửa lúc Chủ tịch đang ký."
        assert kept is (signed.status_code == 200)
        assert form.status == FormStatus.DONE
