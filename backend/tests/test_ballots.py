from datetime import timedelta
from decimal import Decimal
from io import BytesIO

import pytest
from docx import Document
from sqlalchemy import func, select

from app.business.ballot import Ballot, BallotMinutes
from app.business.council import GradingCouncil, OutlineCouncil
from app.business.log import ActivityLog, Email
from app.business.printing import spell_score
from app.data.home import HomeDB
from app.data.period import EnrollmentDB, PeriodDB
from app.data.user import UserDB
from tests.test_forms import confirm, waiting_of
from tests.test_topics import refused

SENT = "Biểu mẫu này đã được gửi."
WRONG = "Điểm phải từ 0 đến 10, tối đa một chữ số thập phân."
INVALID = "không hợp lệ"


def council_of(session, account="sv15"):
    student = UserDB(session).read_by_email(f"{account}@fit.test")
    enrollment = EnrollmentDB(session).read_of(PeriodDB(session).current(), student)
    thesis = HomeDB(session).thesis_of(enrollment)
    return session.scalars(
        select(GradingCouncil).where(GradingCouncil.thesis_id == thesis.id)
    ).one()


def path_of(session, account="sv15"):
    return f"/api/ballots/{council_of(session, account).id}"


def body_of(session, *results, account="sv15", issued=3, unused=0):
    members = council_of(session, account).members
    ballots = [
        {
            "member_id": member.id,
            "score": None if result == INVALID else result,
            "valid": result != INVALID,
        }
        for member, result in zip(members, results, strict=True)
    ]
    return {"issued": issued, "unused": unused, "ballots": ballots}


def send(client, path, ink):
    return client.post(f"{path}/submit", json={"signature": ink})


def test_secretary_sees_only_own_councils(client_as):
    [row] = client_as("gv05").get("/api/ballots").json()
    assert (row["student"], row["place"], row["minutes"]) == ("Dương Hồng Phúc", "Phòng B203", None)
    rows = client_as("gv03").get("/api/ballots").json()
    assert {(row["student"], row["minutes"]) for row in rows} == {
        ("Phan Nhật Quang", "Chờ Trưởng ban kiểm phiếu"),
        ("Tạ Thanh Tâm", "Hoàn thành"),
    }
    assert client_as("gv06").get("/api/ballots").json() == []


def test_blank_minutes_carry_the_council(client_as, session):
    before = session.scalar(select(func.count(BallotMinutes.id)))
    form = client_as("gv05").get(path_of(session)).json()
    assert (form["id"], form["kind"], form["code"], form["status"]) == (
        None,
        "ballot_minutes",
        "Mẫu 7.1",
        "Nháp",
    )
    content = form["content"]
    assert [(item["name"], item["duty"], item["ballot_duty"]) for item in content["ballots"]] == [
        ("Lý Gia Khánh", "Chủ tịch", None),
        ("Bùi Đức Trí", "Thư ký", "Thư ký"),
        ("Hoàng Kim Yến", "Ủy viên phản biện", "Trưởng ban"),
    ]
    assert {(item["score"], item["valid"]) for item in content["ballots"]} == {(None, True)}
    assert (content["valid_count"], content["invalid_count"], content["average"]) == (0, 0, None)
    assert session.scalar(select(func.count(BallotMinutes.id))) == before


@pytest.mark.parametrize(
    ("results", "average", "counts"),
    [
        ((8.0, 8.5, 9.0), 8.5, (3, 0)),
        ((8.0, 8.5, 8.3), 8.3, (3, 0)),
        ((7.0, 8.0, 8.0), 7.7, (3, 0)),
        ((9.9, 10, 10), 10.0, (3, 0)),
        ((8.2, INVALID, 8.3), 8.3, (2, 1)),
        ((7.5, 7.8, INVALID), 7.7, (2, 1)),
        ((0, 10, INVALID), 5.0, (2, 1)),
        ((INVALID, INVALID, 6.4), 6.4, (1, 2)),
        ((INVALID, INVALID, INVALID), None, (0, 3)),
        ((8.0, None, None), 8.0, (1, 0)),
    ],
)
def test_average_counts_only_valid_ballots(client_as, session, results, average, counts):
    body = body_of(session, *results)
    content = client_as("gv05").put(path_of(session), json=body).json()["content"]
    assert content["average"] == average
    assert (content["valid_count"], content["invalid_count"]) == counts


def test_scores_come_with_words(client_as, session):
    body = body_of(session, 8, 8.5, INVALID)
    content = client_as("gv05").put(path_of(session), json=body).json()["content"]
    assert [item["words"] for item in content["ballots"]] == ["tám", "tám phẩy năm", None]
    assert (content["average"], content["average_words"]) == (8.3, "tám phẩy ba")


@pytest.mark.parametrize("score", [10.5, -1, 8.25, 10.01, 100, 1e30])
def test_scores_out_of_range_are_refused(client_as, session, score):
    refused(client_as("gv05").put(path_of(session), json=body_of(session, 8, 8, score)), 422, WRONG)


def test_score_of_an_invalid_ballot_is_dropped(client_as, session):
    body = body_of(session, 8, 8, INVALID)
    body["ballots"][2]["score"] = 12.75
    ballot = client_as("gv05").put(path_of(session), json=body).json()["content"]["ballots"][2]
    assert (ballot["score"], ballot["valid"]) == (None, False)


def test_every_member_has_one_ballot(client_as, session):
    secretary, path = client_as("gv05"), path_of(session)
    message = "Biên bản phải có đủ phiếu của các thành viên hội đồng."
    body = body_of(session, 8, 8, 8)
    refused(secretary.put(path, json={**body, "ballots": body["ballots"][:2]}), 422, message)
    other = body_of(session, 8, 8, 8, account="sv16")
    refused(secretary.put(path, json=other), 422, message)
    for scores in ((8, 8, 8), (7, 7, 7)):
        form = secretary.put(path, json=body_of(session, *scores)).json()
    query = select(Ballot.score).where(Ballot.minutes_id == form["id"])
    assert session.scalars(query).all() == [Decimal("7.0")] * 3


@pytest.mark.parametrize("number", [-1, 100, 40_000])
def test_numbers_of_ballots_are_checked(client_as, session, number):
    for part in ("issued", "unused"):
        body = {**body_of(session, 8, 8, 8), part: number}
        refused(
            client_as("gv05").put(path_of(session), json=body), 422, "Số phiếu phải từ 0 đến 99."
        )


def test_sending_needs_every_part(client_as, session, ink):
    secretary, path = client_as("gv05"), path_of(session)
    missing = "Hãy nhập điểm hoặc ghi phiếu không hợp lệ."
    refused(send(secretary, path, ink), 422, missing)
    for body, message in (
        (body_of(session, 8, None, 8), missing),
        (body_of(session, *[INVALID] * 3), "Biên bản cần ít nhất một phiếu hợp lệ."),
        (
            body_of(session, 8, 8, 8, unused=None),
            "Hãy nhập số phiếu đã phát và số phiếu không dùng.",
        ),
        (
            body_of(session, 8, 8, 8, issued=None),
            "Hãy nhập số phiếu đã phát và số phiếu không dùng.",
        ),
        (
            body_of(session, 8, 8, 8, issued=2),
            "Số phiếu đã phát không được ít hơn số phiếu hợp lệ.",
        ),
    ):
        assert secretary.put(path, json=body).status_code == 200
        refused(send(secretary, path, ink), 422, message)
    secretary.put(path, json=body_of(session, 8, 8, INVALID, issued=2, unused=1))
    refused(send(secretary, path, None), 422, "Hãy ký trước khi gửi.")
    assert send(secretary, path, ink).json()["status"] == "Chờ Trưởng ban kiểm phiếu"


def test_draft_is_seen_only_by_the_secretary(client_as, session):
    form = client_as("gv05").put(path_of(session), json=body_of(session, 8, 8, 8)).json()
    for account in ("gv06", "bm01", "gv01", "quantri"):
        assert client_as(account).get(f"/api/forms/{form['id']}").status_code == 403


def test_minutes_are_confirmed_and_printed(client_as, session, ink):
    secretary, path = client_as("gv05"), path_of(session)
    secretary.put(path, json=body_of(session, 8.5, INVALID, 9, unused=2))
    form = send(secretary, path, ink).json()
    refused(secretary.put(path, json=body_of(session, 8, 8, 8)), 409, SENT)
    refused(send(secretary, path, ink), 409, SENT)
    [item] = [item for item in waiting_of(client_as("gv06")) if item["id"] == form["id"]]
    assert (item["name"], item["student"]) == ("Biên bản kiểm phiếu", "Dương Hồng Phúc")
    assert client_as("sv15").get("/api/home").json()["steps"][3]["status"] == "Chờ kết quả"

    done = confirm(client_as("gv06"), form["id"], ink).json()
    assert (done["status"], done["content"]["average"]) == ("Hoàn thành", 8.8)
    assert {"key": "completed", "name": "Mau_7_1_49.01.104.915.docx"} in done["files"]
    assert client_as("sv15").get("/api/home").json()["steps"][3]["status"] == "8,8 điểm"
    emails = session.scalars(select(Email)).all()
    assert [(email.recipient.email, email.subject) for email in emails] == [
        ("gv06@fit.test", "Biểu mẫu chờ xác nhận: Biên bản kiểm phiếu của Dương Hồng Phúc")
    ]

    file = secretary.get(f"/api/forms/{form['id']}/files/completed")
    document = Document(BytesIO(file.content))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "{{" not in text and "None" not in text
    for part in (
        "Dương Hồng Phúc",
        "Trần Quốc Bảo",
        "Phòng B203",
        "1. Trưởng ban: Hoàng Kim Yến",
        "2. Thư kí: Bùi Đức Trí",
        "Số phiếu đã phát cho các thành viên: 3",
        "Số phiếu còn lại không dùng: 2",
        "- Số phiếu hợp lệ: 2",
        "- Số phiếu không hợp lệ: 1",
    ):
        assert part in text
    rows = [[cell.text for cell in row.cells] for row in document.tables[1].rows]
    assert rows[1:4] == [
        ["Phiếu 1", "8,5", "tám phẩy năm"],
        ["Phiếu 2", "–", "Không hợp lệ"],
        ["Phiếu 3", "9,0", "chín"],
    ]
    assert rows[4][1:] == ["8,8", "tám phẩy tám"]
    left, right = document.tables[2].rows[0].cells
    assert "Hoàng Kim Yến" in left.text and "Bùi Đức Trí" in right.text
    assert len(document.inline_shapes) == 2


@pytest.mark.parametrize(
    ("score", "words"),
    [
        ("8.5", "tám phẩy năm"),
        ("7.7", "bảy phẩy bảy"),
        ("9.0", "chín"),
        ("10", "mười"),
        ("0", "không"),
        ("0.4", "không phẩy bốn"),
    ],
)
def test_scores_are_spelled(score, words):
    assert spell_score(Decimal(score)) == words


@pytest.mark.parametrize("account", ["gv06", "bm01", "gv01", "gv03", "sv15", "quantri"])
def test_only_the_ballot_secretary_writes_minutes(client_as, session, ink, account):
    client, path = client_as(account), path_of(session)
    assert client.get(path).status_code == 403
    assert client.put(path, json=body_of(session, 8, 8, 8)).status_code == 403
    assert send(client, path, ink).status_code == 403


def test_missing_council(client_as, session):
    other = session.scalars(select(OutlineCouncil)).first().id
    for number in (999999, other):
        refused(
            client_as("gv05").get(f"/api/ballots/{number}"), 404, "Không tìm thấy hội đồng chấm."
        )


def test_changed_scores_are_logged_after_the_first_sending(client_as, session, ink):
    secretary, path = client_as("gv05"), path_of(session)
    secretary.put(path, json=body_of(session, 7, 8, 9))
    secretary.put(path, json=body_of(session, 8, 8, 9))
    form = send(secretary, path, ink).json()
    reply = confirm(client_as("gv06"), form["id"], ink, agree=False, comment="Sai phiếu của tôi.")
    assert reply.json()["status"] == "Không đồng ý"
    told = session.scalars(select(Email).order_by(Email.id.desc())).first()
    assert (told.recipient.email, told.subject) == (
        "gv05@fit.test",
        "Biên bản kiểm phiếu: không được đồng ý",
    )

    changes = select(ActivityLog).where(ActivityLog.action == "Đổi điểm chấm")
    assert session.scalars(changes).all() == []
    secretary.put(path, json=body_of(session, 8, 8, 9, unused=1))
    assert session.scalars(changes).all() == []
    secretary.put(path, json=body_of(session, INVALID, 8, 8.5))
    logs = session.scalars(changes.order_by(ActivityLog.id)).all()
    prefix = "Mẫu 7.1. Biên bản kiểm phiếu của Dương Hồng Phúc. Phiếu của"
    assert [log.content for log in logs] == [
        f"{prefix} Lý Gia Khánh: từ 8,0 thành không hợp lệ",
        f"{prefix} Hoàng Kim Yến: từ 9,0 thành 8,5",
    ]
    assert {log.user.email for log in logs} == {"gv05@fit.test"}
    assert send(secretary, path, ink).json()["status"] == "Chờ Trưởng ban kiểm phiếu"


def test_minutes_of_an_ended_period_are_read_only(client_as, session, ink, at):
    secretary, path, body = client_as("gv05"), path_of(session), body_of(session, 8, 8, 8)
    at((PeriodDB(session).current().last_deadline().due_at + timedelta(seconds=1)).isoformat())
    message = "Đợt khóa luận đã kết thúc nên không sửa được."
    refused(secretary.put(path, json=body), 409, message)
    refused(send(secretary, path, ink), 409, message)
    assert secretary.get(path).status_code == 200


def test_first_saves_at_once_keep_three_ballots(race):
    with race.sessions() as session:
        path, council_id = path_of(session), council_of(session).id
        bodies = [body_of(session, 8, 8, 8), body_of(session, 9, 9, 9)]
    secretary = race.sign_in("gv05")
    replies = race.collide(
        "LOCK TABLE ballot_minutes IN SHARE MODE",
        *(lambda b=body: secretary.put(path, json=b) for body in bodies),
    )
    assert [reply.status_code for reply in replies] == [200, 200]
    with race.sessions() as session:
        query = select(BallotMinutes).where(BallotMinutes.council_id == council_id)
        minutes = session.scalars(query).one()
        scores = [item.score for item in minutes.ballots]
        assert len(scores) == 3 and set(scores) in ({Decimal(8)}, {Decimal(9)})
        assert minutes.average == scores[0]
