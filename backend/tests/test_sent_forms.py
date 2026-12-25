from datetime import timedelta

import pytest

from app.business.clock import now
from tests.test_forms import confirm, states
from tests.test_guides import invite
from tests.test_registrations import form_of
from tests.test_withdrawals import withdraw

SENT = "/api/forms/mine"


@pytest.mark.parametrize("account", ["sv01", "sv03", "sv19"])
def test_nothing_is_listed_before_sending(client_as, account):
    assert client_as(account).get(SENT).json() == []


def test_waiting_form_shows_the_level_and_the_opinions(client_as, session):
    [form] = client_as("sv05").get(SENT).json()
    assert (form["code"], form["name"], form["page"]) == (
        "Mẫu 1",
        "Phiếu đăng ký đề tài",
        "/registration",
    )
    assert (form["status"], states(form)) == ("Chờ Bộ môn", ["agreed", "waiting", "next"])
    first = form["levels"][0]
    assert (first["person"], first["comment"]) == ("Trần Quốc Bảo", "Đồng ý hướng dẫn.")
    assert form["waiting_since"] == first["at"] > form["submitted_at"]
    assert form["submitted_at"] == form_of(session, "sv05").submitted_at.isoformat()


def test_every_sent_form_is_listed(client_as):
    registration, outline = client_as("sv09").get(SENT).json()
    assert (registration["status"], registration["waiting_since"]) == ("Hoàn thành", None)
    assert states(registration) == ["agreed"] * 3
    assert (outline["name"], outline["page"]) == ("Đề cương", "/outline")
    assert (outline["status"], states(outline)) == ("Chờ GVHD chính", ["waiting", "next", "next"])
    assert outline["waiting_since"] == outline["submitted_at"]


def test_returned_form_shows_who_disagreed(client_as):
    [form] = client_as("sv07").get(SENT).json()
    assert (form["status"], states(form)) == ("Không đồng ý", ["rejected", "next", "next"])
    assert form["levels"][0]["comment"].startswith("Bảng điểm chưa có học kỳ gần nhất.")
    assert form["waiting_since"] is None


def test_withdrawn_form_stays_in_the_list(client_as, session):
    withdraw(client_as("sv04"), form_of(session, "sv04").id)
    [form] = client_as("sv04").get(SENT).json()
    assert (form["status"], form["waiting_since"], states(form)) == ("Nháp", None, ["next"] * 3)


def test_waiting_starts_again_after_a_refused_invitation(client_as, session, ink, at):
    form_id, first = form_of(session, "sv04").id, now() + timedelta(days=1)
    second = first + timedelta(days=1)
    at(first.isoformat())
    invite(client_as("gv01"), session, form_id, ink, "gv07", capable=True)
    [form] = client_as("sv04").get(SENT).json()
    assert (form["status"], form["waiting_since"]) == ("Chờ GVHD phụ", first.isoformat())
    assert form["levels"][0]["note"] == "Xác nhận SV đủ năng lực làm khóa luận."
    at(second.isoformat())
    confirm(client_as("gv07"), form_id, ink, agree=False, comment="Tôi bận.")
    [form] = client_as("sv04").get(SENT).json()
    assert (form["status"], form["waiting_since"]) == ("Chờ GVHD chính", second.isoformat())
    assert states(form) == ["waiting", "next", "next"]


def test_only_students_have_sent_forms(client_as):
    assert client_as("gv01").get(SENT).status_code == 403
