from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.business.clock import now
from app.main import app
from tests.test_forms import confirm, signatures
from tests.test_registrations import form_of
from tests.test_topics import refused

GONE = "Mã QR này không còn dùng được."
SUBJECT = "Phiếu đăng ký đề tài khóa luận tốt nghiệp, SV Phạm Thùy Dương"


@pytest.fixture
def phone(client):
    return TestClient(app)


def open_code(client):
    reply = client.post("/api/signings", json={"subject": SUBJECT})
    assert reply.status_code == 201
    return f"/api/signings/{reply.json()['code']}"


def sign(phone, path, image):
    return phone.put(f"{path}/signature", json={"signature": image})


def test_signature_made_on_a_phone_reaches_the_form(client_as, session, phone, ink):
    lecturer = client_as("gv01")
    path = open_code(lecturer)
    assert lecturer.get(path).json() == {"signature": None}
    signer = phone.get(f"{path}/signer").json()
    assert signer == {"name": "Trần Quốc Bảo", "subject": SUBJECT}
    assert sign(phone, path, ink).status_code == 204
    signature = lecturer.get(path).json()["signature"]
    assert signature == ink
    form = confirm(lecturer, form_of(session, "sv04").id, signature).json()
    assert signatures(form)[1] == ink


def test_code_works_once(client_as, phone, ink):
    path = open_code(client_as("gv01"))
    sign(phone, path, ink)
    refused(phone.get(f"{path}/signer"), 409, GONE)
    refused(sign(phone, path, ink), 409, GONE)
    assert client_as("gv01").get(path).json()["signature"] == ink


def test_code_works_for_ten_minutes(client_as, phone, ink, at):
    lecturer, start = client_as("gv01"), now()
    at(start.isoformat())
    path = open_code(lecturer)
    at((start + timedelta(minutes=10)).isoformat())
    assert phone.get(f"{path}/signer").status_code == 200
    at((start + timedelta(minutes=10, seconds=1)).isoformat())
    refused(phone.get(f"{path}/signer"), 409, GONE)
    refused(sign(phone, path, ink), 409, GONE)
    refused(lecturer.get(path), 409, GONE)


def test_closed_code_stops_working(client_as, phone, ink):
    path = open_code(client_as("gv01"))
    assert client_as("gv02").delete(path).status_code == 204
    assert phone.get(f"{path}/signer").status_code == 200
    assert client_as("gv01").delete(path).status_code == 204
    refused(phone.get(f"{path}/signer"), 409, GONE)
    refused(sign(phone, path, ink), 409, GONE)
    assert client_as("gv01").delete(path).status_code == 204


def test_signature_is_read_only_by_its_owner(client_as, phone, ink):
    path = open_code(client_as("gv01"))
    sign(phone, path, ink)
    refused(client_as("gv02").get(path), 409, GONE)
    assert phone.get(path).status_code == 401


@pytest.mark.parametrize("image", [None, "", "chữ ký", "data:image/png;base64,iVBORw0KGgo="])
def test_broken_picture_does_not_use_up_the_code(client_as, phone, ink, image):
    path = open_code(client_as("sv04"))
    refused(sign(phone, path, image), 422, "Ảnh chữ ký không hợp lệ. Hãy ký lại.")
    assert sign(phone, path, ink).status_code == 204


def test_only_signed_in_people_open_codes(phone):
    assert phone.post("/api/signings", json={"subject": SUBJECT}).status_code == 401


def test_unknown_code(client_as, phone, ink):
    refused(phone.get("/api/signings/khong-co/signer"), 409, GONE)
    refused(sign(phone, "/api/signings/khong-co", ink), 409, GONE)
    refused(client_as("gv01").get("/api/signings/khong-co"), 409, GONE)


def test_oldest_code_gives_way_to_the_sixth(client_as, phone):
    other = open_code(client_as("gv02"))
    paths = [open_code(client_as("gv01")) for _ in range(6)]
    states = [phone.get(f"{path}/signer").status_code for path in paths]
    assert states == [409, *[200] * 5]
    assert phone.get(f"{other}/signer").status_code == 200
