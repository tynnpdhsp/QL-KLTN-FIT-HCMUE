from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.business.period import Period
from app.business.remuneration import Regulation, Remuneration
from app.business.status import DeadlineName
from app.data.period import DeadlineDB, EnrollmentDB, PeriodDB
from app.data.user import UserDB
from tests.test_topics import refused

OLD, NEW = "2025 – 2026", "2026 – 2027"
NUMBERS = ("supervised", "paid", "chair", "secretary", "reviewer")
EXPECTED = {
    1: {
        "gv01": (6, 5, 0, 0, 0),
        "gv02": (1, 1, 0, 0, 0),
        "gv03": (0, 0, 0, 1, 0),
        "gv04": (0, 0, 0, 0, 2),
        "gv05": (0, 0, 0, 6, 0),
        "gv06": (0, 0, 0, 0, 5),
        "bm01": (0, 0, 4, 0, 0),
        "bm02": (0, 0, 3, 0, 0),
    },
    2: {
        "gv01": (1, 0, 0, 0, 0),
        "gv03": (0, 0, 0, 2, 0),
        "gv04": (0, 0, 0, 0, 1),
        "gv05": (1, 1, 0, 0, 0),
        "gv06": (0, 0, 0, 0, 1),
        "bm01": (0, 0, 1, 0, 0),
        "bm02": (0, 0, 1, 0, 0),
    },
}
TOTALS = {1: (7, 6, 7, 7, 7), 2: (2, 1, 2, 2, 2)}


def person(session, account):
    return UserDB(session).read_by_email(f"{account}@fit.test")


def round_of(session, year, number):
    period = session.scalars(select(Period).where(Period.year == year)).one()
    return period.rounds[number - 1]


@pytest.fixture
def table(client_as, session):
    def read(year, number, account="quantri"):
        params = {"round_id": round_of(session, year, number).id}
        return client_as(account).get("/api/remuneration", params=params).json()

    return read


@pytest.fixture
def numbers(table, session):
    def read(year, number):
        accounts = {
            person(session, f"{kind}{index:02}").id: f"{kind}{index:02}"
            for kind, count in (("gv", 6), ("bm", 4))
            for index in range(1, count + 1)
        }
        rows = table(year, number)["rows"]
        return {accounts[row["lecturer"]["id"]]: tuple(row[n] for n in NUMBERS) for row in rows}

    return read


def adjust(session, account, round_, *values):
    lecturer = person(session, account)
    row = dict(zip(NUMBERS, values, strict=True))
    session.add(Remuneration(lecturer=lecturer, round=round_, **row))
    session.flush()


@pytest.mark.parametrize("number", [1, 2])
def test_numbers_of_the_ended_period(table, numbers, number):
    assert numbers(OLD, number) == EXPECTED[number]
    reply = table(OLD, number)
    assert (reply["year"], reply["round"], reply["limit"]) == (OLD, number, 5)
    assert tuple(reply["total"][name] for name in NUMBERS) == TOTALS[number]
    assert not any(row["adjusted"] for row in reply["rows"])


def test_rows_are_sorted_by_given_name(table):
    names = [row["lecturer"]["name"] for row in table(OLD, 1)["rows"]]
    assert names == [
        "Nguyễn Thị Mai Anh",
        "Trần Quốc Bảo",
        "Võ Thành Đạt",
        "Lý Gia Khánh",
        "Đặng Ngọc Lan",
        "Phan Văn Lộc",
        "Bùi Đức Trí",
        "Hoàng Kim Yến",
    ]
    assert table(OLD, 1)["rows"][2]["lecturer"]["degree"] == "Thạc sĩ"


def test_adjusted_row_replaces_all_numbers_and_counts_for_round_two(table, numbers, session):
    adjust(session, "gv01", round_of(session, OLD, 1), 6, 4, 0, 1, 0)
    assert numbers(OLD, 1) == {**EXPECTED[1], "gv01": (6, 4, 0, 1, 0)}
    assert numbers(OLD, 2) == {**EXPECTED[2], "gv01": (1, 1, 0, 0, 0)}
    rows = table(OLD, 1)["rows"]
    assert [r["lecturer"]["name"] for r in rows if r["adjusted"]] == ["Trần Quốc Bảo"]
    assert table(OLD, 1)["total"]["paid"] == 5


def test_adjusting_above_the_limit_leaves_nothing_for_round_two(numbers, session):
    adjust(session, "gv01", round_of(session, OLD, 1), 6, 6, 0, 0, 0)
    assert numbers(OLD, 2)["gv01"] == (1, 0, 0, 0, 0)


def test_lecturer_without_any_number_is_hidden(numbers, session):
    adjust(session, "gv02", round_of(session, OLD, 1), 0, 0, 0, 0, 0)
    assert "gv02" not in numbers(OLD, 1)


def test_current_round_counts_students_until_the_deadline(numbers, session, at):
    councils = {
        "bm01": (0, 0, 2, 0, 0),
        "bm02": (0, 0, 1, 0, 0),
        "gv03": (1, 1, 0, 2, 0),
        "gv05": (0, 0, 0, 1, 0),
        "gv06": (1, 1, 0, 0, 2),
    }
    before = {"gv01": (3, 3, 0, 0, 0), "gv02": (1, 1, 0, 0, 0), "gv04": (4, 4, 0, 0, 1)}
    assert numbers(NEW, 1) == {**councils, **before}

    period = PeriodDB(session).current()
    due_at = DeadlineDB(session).read_one(period, DeadlineName.THESIS, period.rounds[0]).due_at
    at((due_at + timedelta(seconds=1)).isoformat())
    after = {
        "gv01": (2, 2, 0, 0, 0),
        "gv03": (0, 0, 0, 2, 0),
        "gv04": (3, 3, 0, 0, 1),
        "gv06": (0, 0, 0, 0, 2),
    }
    assert numbers(NEW, 1) == {**councils, **before, **after}


def test_chosen_second_supervisor_is_paid(numbers, session):
    period = PeriodDB(session).current()
    enrollment = EnrollmentDB(session).read_of(period, person(session, "sv17"))
    main, second = enrollment.supervisors
    assert numbers(NEW, 1)["gv01"][0] == 3
    second.paid = True
    session.flush()
    assert (numbers(NEW, 1)["gv01"][0], numbers(NEW, 1)["gv05"][0]) == (2, 1)
    second.paid, main.paid = None, True
    session.flush()
    assert numbers(NEW, 1)["gv01"][0] == 3


def test_limit_follows_the_date_of_the_period(table, numbers, session):
    change = {"max_paid_topics": 2, "pass_score": Decimal("4.0")}
    session.add(Regulation(**change, effective_on=date(2026, 9, 1)))
    session.add(Regulation(max_paid_topics=9, pass_score=4, effective_on=date(2099, 1, 1)))
    session.flush()
    assert (table(OLD, 1)["limit"], numbers(OLD, 1)["gv01"][1]) == (5, 5)
    assert (table(NEW, 1)["limit"], numbers(NEW, 1)["gv01"][1]) == (2, 2)


def test_no_regulation_yet(client_as, session):
    session.scalars(select(Regulation)).one().effective_on = date(2099, 1, 1)
    session.flush()
    params = {"round_id": round_of(session, NEW, 1).id}
    reply = client_as("quantri").get("/api/remuneration", params=params)
    refused(reply, 404, "Chưa có mức quy định áp dụng cho năm học này.")


def test_empty_round(client_as, session):
    client_as("quantri").post("/api/periods", json={"start_year": 2027})
    params = {"round_id": round_of(session, "2027 – 2028", 1).id}
    reply = client_as("quantri").get("/api/remuneration", params=params).json()
    assert (reply["rows"], set(reply["total"].values())) == ([], {0})


def test_viewing_writes_nothing(table, session):
    for number in (1, 2):
        table(OLD, number)
    assert session.scalars(select(Remuneration)).all() == []


@pytest.mark.parametrize("account", ["quantri", "bcnkhoa", "thukykhoa"])
def test_who_may_view(table, account):
    assert table(OLD, 1, account)["total"]["supervised"] == 7


@pytest.mark.parametrize("account", ["gv01", "bm01", "sv01", "hotro"])
def test_everyone_else_gets_403(client_as, session, account):
    params = {"round_id": round_of(session, OLD, 1).id}
    assert client_as(account).get("/api/remuneration", params=params).status_code == 403


def test_unknown_round(client_as):
    reply = client_as("quantri").get("/api/remuneration", params={"round_id": 999999})
    refused(reply, 404, "Không tìm thấy đợt báo cáo.")
