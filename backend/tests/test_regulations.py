from datetime import date

import pytest
from sqlalchemy import func, select

from app.business.remuneration import Regulation, RegulationQuota
from app.data.period import PeriodDB
from tests.test_topics import refused

PATH = "/api/regulations"
QUOTA = "Số SV tối đa phải là số nguyên từ 1 đến 100."
PAID = "Số đề tài tối đa phải là số nguyên từ 1 đến 100."
SCORE = "Mức điểm đạt phải từ 0 đến 10, tối đa một chữ số thập phân."


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


def values(limits=(3, 5, 9, 12), paid=5, score=4.0):
    ranks = ("Thạc sĩ", "Tiến sĩ", "Phó giáo sư", "Giáo sư")
    quotas = [
        {"rank": rank, "max_students": limit} for rank, limit in zip(ranks, limits, strict=True)
    ]
    return {"quotas": quotas, "max_paid_topics": paid, "pass_score": score}


def count(session):
    return session.scalar(select(func.count()).select_from(Regulation))


def limit_of(client, round_id):
    return client.get(f"/api/remuneration?round_id={round_id}").json()["limit"]


def rounds(client):
    return {
        (item["year"], item["number"]): item["id"]
        for item in client.get("/api/periods/rounds").json()
    }


def test_levels_in_force_are_shown(admin):
    assert admin.get(PATH).json() == {**values(), "effective_on": "2025-09-01"}


def test_saved_levels_are_shown_again(admin, client_as, session, at):
    at("2027-01-10T08:00")
    changed = values((4, 6, 10, 13), 6, 5.5)
    reply = admin.post(PATH, json=changed)
    assert reply.status_code == 200
    assert admin.get(PATH).json() == {**changed, "effective_on": "2027-01-10"}
    notes = [card["note"] for card in client_as("gv05").get("/api/home").json()["cards"]]
    assert "tính 0,5 trên mức tối đa 4 SV" in notes
    old = session.scalars(select(Regulation).order_by(Regulation.id)).first()
    assert (old.max_paid_topics, old.effective_on, count(session)) == (5, date(2025, 9, 1), 2)


def test_saving_the_same_levels_adds_nothing(admin, session):
    assert admin.post(PATH, json=values(score=4)).json()["effective_on"] == "2025-09-01"
    assert count(session) == 1


def test_two_changes_in_one_day_keep_the_last(admin, session):
    admin.post(PATH, json=values(paid=6))
    admin.post(PATH, json=values(paid=7))
    assert admin.get(PATH).json()["max_paid_topics"] == 7
    current = rounds(admin)[("2026 – 2027", 1)]
    assert limit_of(admin, current) == 7


def test_ended_period_keeps_its_numbers(admin):
    old = [rounds(admin)[("2025 – 2026", number)] for number in (1, 2)]
    before = [admin.get(f"/api/remuneration?round_id={item}").json() for item in old]
    admin.post(PATH, json=values((1, 1, 1, 1), 1, 9.0))
    after = [admin.get(f"/api/remuneration?round_id={item}").json() for item in old]
    assert after == before
    assert limit_of(admin, rounds(admin)[("2026 – 2027", 1)]) == 1


def test_period_that_ended_today_keeps_its_numbers_too(admin, session, at):
    at("2027-01-10T08:00")
    period = PeriodDB(session).current()
    deadline = period.last_deadline()
    path = f"/api/periods/{period.id}/deadlines/{deadline.id}"
    assert admin.put(path, json={"due_at": "2027-01-10T07:00"}).json()["locked"] is True
    ended = rounds(admin)[("2026 – 2027", 1)]
    assert admin.post(PATH, json=values(paid=1)).json()["effective_on"] == "2027-01-11"
    assert admin.get(PATH).json()["max_paid_topics"] == 1
    assert limit_of(admin, ended) == 5
    at("2027-01-11T08:00")
    assert limit_of(admin, ended) == 5
    assert admin.post(PATH, json=values(paid=2)).json()["effective_on"] == "2027-01-11"


def test_first_levels_of_an_empty_system(admin, session):
    for kind in (RegulationQuota, Regulation):
        for item in session.scalars(select(kind)):
            session.delete(item)
        session.flush()
    assert admin.get(PATH).json() is None
    admin.post(PATH, json=values())
    assert admin.get(PATH).json()["max_paid_topics"] == 5


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (values((0, 5, 9, 12)), QUOTA),
        (values((3, -1, 9, 12)), QUOTA),
        (values((3, 5, None, 12)), QUOTA),
        (values((3, 5, 9, 101)), QUOTA),
        ({**values(), "quotas": []}, QUOTA),
        ({**values(), "quotas": [{"rank": "Cử nhân", "max_students": 1}]}, QUOTA),
        (values(paid=0), PAID),
        (values(paid=None), PAID),
        (values(score=-0.1), SCORE),
        (values(score=10.5), SCORE),
        (values(score=4.25), SCORE),
        (values(score=None), SCORE),
    ],
)
def test_levels_are_checked(admin, session, body, message):
    refused(admin.post(PATH, json=body), 422, message)
    assert count(session) == 1


@pytest.mark.parametrize("wrong", [values((2.5, 5, 9, 12)), values(paid=2.5)])
def test_halves_are_not_whole_numbers(admin, session, wrong):
    assert admin.post(PATH, json=wrong).status_code == 422
    assert count(session) == 1


@pytest.mark.parametrize("score", [0, 4, 9.9, 10])
def test_edges_of_the_pass_score(admin, score):
    assert admin.post(PATH, json=values(paid=8, score=score)).json()["pass_score"] == score


@pytest.mark.parametrize("name", ["sv01", "gv01", "bm01", "bcnkhoa", "thukykhoa", "hotro"])
def test_only_the_admin_sets_levels(client_as, name):
    assert client_as(name).get(PATH).status_code == 403
    assert client_as(name).post(PATH, json=values()).status_code == 403
