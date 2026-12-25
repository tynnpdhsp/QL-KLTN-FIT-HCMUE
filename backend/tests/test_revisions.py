from datetime import timedelta

import pytest
from sqlalchemy import select

from app.business.clock import now
from app.business.log import Email
from app.business.status import DeadlineName
from app.data.period import DeadlineDB, PeriodDB
from tests.test_councils import arrange, in_days, receivers, schedule
from tests.test_forms import confirm, waiting_of
from tests.test_outlines import CHANGES, MINE, RECORD, minutes_path, outline_of, words
from tests.test_reviews import OPINION, conclude, hearings, sign
from tests.test_topics import refused

BEGUN = "Hội đồng đã bắt đầu xét bản nộp lại nên không thay được."


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


@pytest.fixture
def revised(sample_file):
    return sample_file("khoa_luan.docx"), sample_file("khoa_luan.pdf")


def submit(client, *files):
    parts = {name.split(".")[-1]: (name, data) for name, data in files}
    return client.put(f"{MINE}/revision", files=parts)


def download(client, session, student, key):
    return client.get(f"/api/forms/{outline_of(session, student).id}/files/{key}")


def record(client_as, session, ink, student, secretary, **changes):
    client, path = client_as(secretary), minutes_path(session, student)
    client.put(path, json={**RECORD, **changes})
    return client.post(f"{path}/submit", json={"signature": ink})


def test_changed_outline_is_kept_beside_the_approved_one(client_as, session, revised, ink):
    student = client_as("sv25")
    before = student.get(MINE).json()["content"]["revision"]
    assert (before["again"], before["sent"], before["refusal"]) == (False, False, None)
    form = submit(student, *revised).json()
    assert (form["status"], form["content"]["revision"]["sent"]) == ("Hoàn thành", True)
    assert [item["name"] for item in form["files"]][2:4] == [
        "De_cuong_chinh_sua_49.01.104.925.docx",
        "De_cuong_chinh_sua_49.01.104.925.pdf",
    ]
    for account in ("gv03", "bm04", "bcnkhoa", "sv25"):
        reply = download(client_as(account), session, "sv25", "revised_pdf")
        assert reply.content == revised[1][1]
    assert client_as("sv26").get(reply.request.url.path).status_code == 403
    assert download(student, session, "sv25", "pdf").content != revised[1][1]
    assert waiting_of(client_as("gv03")) == []
    assert session.scalars(select(Email)).all() == []
    assert len(outline_of(session, "sv25").minutes) == 1


def test_changed_outline_may_be_replaced(client_as, session, revised, sample_file):
    student = client_as("sv25")
    submit(student, *revised)
    other = sample_file("de_cuong.docx"), sample_file("de_cuong.pdf")
    assert submit(student, *other).status_code == 200
    assert download(student, session, "sv25", "revised_docx").content == other[0][1]


@pytest.mark.parametrize("account", ["sv25", "sv26"])
def test_wrong_files_keep_the_old_ones(client_as, session, revised, sample_file, account):
    student = client_as(account)
    both = "Hãy tải lên đủ tệp .docx và tệp .pdf."
    refused(submit(student, revised[0]), 422, both)
    refused(submit(student, revised[1]), 422, both)
    fake = ("khoa_luan.docx", sample_file("khoa_luan.pdf")[1])
    refused(submit(student, fake, revised[1]), 422, "Tệp không đúng định dạng .docx.")
    big = ("khoa_luan.pdf", b"%PDF-" + b"0" * (20 * 1024 * 1024))
    refused(submit(student, revised[0], big), 422, "Tệp lớn hơn giới hạn 20 MB của đợt.")
    outline = outline_of(session, account)
    assert (outline.revised_docx, outline.revised_pdf, len(outline.minutes)) == (None, None, 1)


def test_outline_without_a_reason_is_not_changed(client_as, session, revised, ink):
    waits = "Hội đồng chưa kết luận về đề cương của bạn."
    for account in ("sv08", "sv09", "sv10", "sv11", "sv23", "sv24"):
        refused(submit(client_as(account), *revised), 409, waits)
    assert outline_of(session, "sv08") is None
    passed = "Hội đồng đã thông qua đề cương nên bạn không phải nộp lại."
    refused(submit(client_as("sv12"), *revised), 409, passed)
    early = "Bạn nộp đề cương sau khi phiếu đăng ký được BCN Khoa đồng ý."
    refused(submit(client_as("sv04"), *revised), 409, early)
    conclude(client_as, session, ink, conclusion="Không thông qua đề cương", allow_resubmit=False)
    refused(submit(client_as("sv10"), *revised), 409, "Hội đồng không cho nộp lại đề cương.")
    revision = client_as("sv10").get(MINE).json()["content"]["revision"]
    assert revision is None


def test_revision_has_its_own_deadline(client_as, session, revised, at):
    period, deadlines = PeriodDB(session).current(), DeadlineDB(session)
    first = deadlines.read_one(period, DeadlineName.OUTLINE).due_at
    last = deadlines.read_one(period, DeadlineName.REVISED_OUTLINE).due_at
    assert first < last
    at(last.isoformat())
    assert submit(client_as("sv25"), *revised).status_code == 200
    at((last + timedelta(seconds=1)).isoformat())
    late = "Đã qua hạn nộp đề cương đã chỉnh sửa."
    refused(submit(client_as("sv25"), *revised), 409, late)
    refused(submit(client_as("sv26"), *revised), 409, late)
    revision = client_as("sv26").get(MINE).json()["content"]["revision"]
    assert (revision["refusal"], revision["deadline"]["locked"]) == (late, True)
    home = client_as("sv26").get("/api/home").json()["task"]
    assert (home["title"], home["note"]) == (
        "Hội đồng không thông qua đề cương",
        "Đã qua hạn nộp lại đề cương.",
    )


def test_resubmitted_outline_returns_to_its_council(client_as, admin, session, revised):
    council = outline_of(session, "sv26").council_id
    form = submit(client_as("sv26"), *revised).json()
    content = form["content"]
    assert (form["status"], content["hearing"], content["conclusion"]) == ("Hoàn thành", 2, None)
    assert (content["revision"]["again"], content["revision"]["sent"]) == (True, True)
    outline = outline_of(session, "sv26")
    assert (outline.council_id, outline.enrollment.round) == (council, None)
    [row] = [
        item
        for item in client_as("gv04").get("/api/outlines/assigned").json()
        if item["student"] == "La Chí Bảo"
    ]
    assert (row["minutes"], row["meets_at"]) == (None, None)
    [row] = [
        item
        for item in client_as("bm04").get("/api/outlines/reviews").json()
        if item["student"] == "La Chí Bảo"
    ]
    assert (row["hearing"], row["review"], row["stage"]) == (2, None, "Chờ lịch họp")
    assert [item["key"] for item in form["files"]] == [
        *("docx", "pdf", "hearing_2_docx", "hearing_2_pdf", "completed"),
    ]
    reply = download(client_as("bm04"), session, "sv26", "hearing_2_pdf")
    assert reply.content == revised[1][1]
    assert admin.get("/api/auth/me").json()["waiting"]["/outline-councils"] == 3
    assert session.scalars(select(Email)).all() == []


def test_records_of_the_last_hearing_remain(client_as, session, revised):
    student = client_as("sv26")
    [before] = hearings(student)
    submit(student, *revised)
    assert hearings(student) == [before]
    for form_id in (before["minutes"]["id"], *(item["id"] for item in before["reviews"])):
        for account in ("sv26", "bm04", "gv06"):
            client = client_as(account)
            assert client.get(f"/api/forms/{form_id}").status_code == 200
            assert client.get(f"/api/forms/{form_id}/files/completed").status_code == 200
    first, second = (
        client_as("bm04")
        .get(MINUTES.format(outline_of(session, "sv26").id))
        .json()["content"]["hearings"]
    )
    assert first["minutes"]["conclusion"] == "Không thông qua đề cương"
    assert (second["over"], second["minutes"], second["reviews"]) == (False, None, [])


MINUTES = "/api/outlines/{}/review"


def test_resubmitted_outline_may_be_replaced_until_the_council_begins(
    client_as, session, revised, ink
):
    student = client_as("sv27")
    assert submit(student, *revised).status_code == 200
    assert len(outline_of(session, "sv27").minutes) == 2
    draft = {**OPINION, "conclusion": None}
    client_as("bm03").put(MINUTES.format(outline_of(session, "sv27").id), json=draft)
    assert submit(student, *revised).status_code == 200
    sign(client_as("bm04"), session, ink, "sv27")
    refused(submit(student, *revised), 409, BEGUN)


def test_written_minutes_also_stop_a_replacement(client_as, session, revised):
    client_as("gv04").put(minutes_path(session, "sv27"), json=RECORD)
    refused(submit(client_as("sv27"), *revised), 409, BEGUN)


def test_minutes_of_a_new_hearing_need_a_new_meeting(client_as, admin, session, ink):
    reply = record(client_as, session, ink, "sv27", "gv04")
    message = "Lần xét này chưa có lịch họp. Hãy báo Quản trị đặt lịch rồi gửi biên bản."
    refused(reply, 409, message)
    schedule(admin, 2, in_days(2))
    assert record(client_as, session, ink, "sv27", "gv04").status_code == 200


def test_second_hearing_runs_to_the_end(client_as, admin, session, ink, at, revised):
    student = client_as("sv27")
    schedule(admin, 2, in_days(2), "Phòng B101")
    for account in ("bm04", "gv04", "bm03"):
        assert sign(client_as(account), session, ink, "sv27").status_code == 200
    at(in_days(2).isoformat())
    minutes = record(client_as, session, ink, "sv27", "gv04", conclusion=CHANGES).json()
    assert minutes["content"]["hearing"] == 2
    assert confirm(client_as("bm04"), minutes["id"], ink).status_code == 200
    assert outline_of(session, "sv27").enrollment.round.number == 1

    first, second = hearings(student)
    assert (first["minutes"]["conclusion"], second["minutes"]["conclusion"]) == (
        "Không thông qua đề cương",
        CHANGES,
    )
    assert (first["place"], second["place"]) == ("Phòng A101", "Phòng B101")
    assert first["meets_at"] < second["meets_at"]
    assert not {item["id"] for item in first["reviews"]} & {
        item["id"] for item in second["reviews"]
    }
    old = student.get(f"/api/forms/{first['minutes']['id']}/files/completed").content
    new = student.get(f"/api/forms/{second['minutes']['id']}/files/completed").content
    assert "Phòng A101" in words(old)[1] and "Phòng B101" in words(new)[1]

    revision = student.get(MINE).json()["content"]["revision"]
    assert (revision["again"], revision["sent"]) == (False, False)
    task = student.get("/api/home").json()["task"]
    assert task["title"] == "Nộp đề cương đã chỉnh sửa"
    heard = download(student, session, "sv27", "hearing_2_docx").content
    assert submit(student, *revised).json()["content"]["revision"]["sent"] is True
    assert student.get("/api/home").json()["task"]["title"] == "Nộp khóa luận"
    assert download(student, session, "sv27", "revised_docx").content == revised[0][1]
    assert download(student, session, "sv27", "hearing_2_docx").content == heard != revised[0][1]


def test_outline_may_fail_twice(client_as, admin, session, ink, revised, at):
    schedule(admin, 2, in_days(2))
    at(in_days(2).isoformat())
    failed = {"conclusion": "Không thông qua đề cương", "allow_resubmit": True}
    minutes = record(client_as, session, ink, "sv27", "gv04", **failed).json()
    confirm(client_as("bm04"), minutes["id"], ink)
    content = submit(client_as("sv27"), *revised).json()["content"]
    assert (content["hearing"], len(content["hearings"])) == (3, 2)
    assert outline_of(session, "sv27").hearing.meeting.at is None


@pytest.mark.parametrize(
    ("result", "what"),
    [
        ({"conclusion": CHANGES}, "bản đã chỉnh sửa"),
        ({"conclusion": "Không thông qua đề cương", "allow_resubmit": True}, "lại"),
    ],
)
def test_conclusion_tells_the_deadline(client_as, session, ink, result, what):
    conclude(client_as, session, ink, **result)
    deadline = DeadlineDB(session).read_one(
        PeriodDB(session).current(), DeadlineName.REVISED_OUTLINE
    )
    email = session.scalars(select(Email).order_by(Email.id.desc())).first()
    assert f"Hạn nộp {what} là {deadline.due_at:%H:%M %d/%m/%Y}." in email.body
    assert receivers(session) == ["bm02", "sv10"]


def test_draft_minutes_are_not_passed_to_a_new_secretary(client_as, admin, session, ink):
    path = minutes_path(session, "sv24")
    client_as("gv05").put(path, json=RECORD)
    arrange(admin, session, 4, "bm03", "gv01", "bm04")
    form = client_as("gv01").get(path).json()
    assert (form["id"], form["content"]["progress"]) == (None, None)
    refused(
        client_as("gv01").post(f"{path}/submit", json={"signature": ink}),
        422,
        "Hãy nhập đủ các mục của biên bản.",
    )
    assert client_as("gv01").put(path, json=RECORD).json()["status"] == "Nháp"
    assert client_as("gv05").get(path).status_code == 403


def test_supervisor_finds_the_outline_of_each_student(client_as, session):
    rows = {row["name"]: row for row in client_as("gv03").get("/api/home").json()["students"]}
    assert rows["Hà Ngọc Trâm"]["outline_id"] == outline_of(session, "sv25").id
    assert rows["Đoàn Thanh Vy"]["outline_id"] is None


def test_home_shows_the_next_meeting(client_as, admin):
    note = client_as("sv27").get("/api/home").json()["task"]["note"]
    assert note == ""
    schedule(admin, 2, in_days(2))
    note = client_as("sv27").get("/api/home").json()["task"]["note"]
    assert note == f"Lịch họp: {in_days(2):%H:%M %d/%m/%Y}, Phòng C301."
    assert now() < in_days(2)


def test_revision_sent_twice_at_once_opens_one_hearing(race, revised):
    student = race.sign_in("sv26")
    with race.sessions() as session:
        outline_id = outline_of(session, "sv26").id
    lock = f'SELECT 1 FROM "Mẫu" WHERE "mã mẫu" = {outline_id} FOR UPDATE'
    send = lambda: submit(student, *revised)  # noqa: E731
    assert [reply.status_code for reply in race.collide(lock, send, send)] == [200, 200]
    with race.sessions() as session:
        assert len(outline_of(session, "sv26").minutes) == 2
