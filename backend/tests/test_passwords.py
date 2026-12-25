import re

import pytest
from sqlalchemy import select

from app.api import auth
from app.api.deps import COOKIE
from app.business.log import Email
from app.business.status import UserStatus
from app.data.user import UserDB
from app.infrastructure import security
from sample.people import PASSWORD
from tests.test_auth import login
from tests.test_topics import refused

NEW = "mat-khau-moi"
DEAD = "Đường dẫn này không còn dùng được."
SHORT = "Mật khẩu phải có ít nhất 8 ký tự."


@pytest.fixture(autouse=True)
def fresh_guard(monkeypatch):
    monkeypatch.setattr(auth, "guard", auth.security.LoginGuard())


def forgot(client, account):
    return client.post("/api/auth/forgot", json={"email": f"{account}@fit.test"})


def token_in(email):
    return re.search(r"/set-password\?token=(\S+)", email.body).group(1)


def sent(session):
    return session.scalars(select(Email).order_by(Email.id)).all()


def set_by_link(client, token, password=NEW):
    return client.post("/api/auth/password", json={"token": token, "password": password})


def test_forgotten_password_is_set_through_the_email(client, session):
    assert forgot(client, "sv01").status_code == 204
    [email] = sent(session)
    assert (email.recipient.email, email.subject) == ("sv01@fit.test", "Đặt lại mật khẩu")
    assert email.body.startswith("Chào Nguyễn Hoàng An,")
    token = token_in(email)
    owner = client.post("/api/auth/link", json={"token": token}).json()
    assert owner == {"name": "Nguyễn Hoàng An", "email": "sv01@fit.test"}

    assert set_by_link(client, token).status_code == 204
    assert login(client, "sv01", NEW).status_code == 200
    assert login(client, "sv01", PASSWORD).status_code == 401


def test_link_works_only_once(client, session):
    forgot(client, "sv01")
    token = token_in(sent(session)[0])
    set_by_link(client, token)
    refused(set_by_link(client, token, "mat-khau-khac"), 409, DEAD)
    refused(client.post("/api/auth/link", json={"token": token}), 409, DEAD)
    assert login(client, "sv01", NEW).status_code == 200


def test_unknown_and_locked_accounts_get_no_email(client, session):
    UserDB(session).read_by_email("sv02@fit.test").status = UserStatus.LOCKED
    session.flush()
    for account in ("khong-co", "sv02"):
        assert forgot(client, account).status_code == 204
    assert sent(session) == []


def test_one_email_every_five_minutes(client, session, at):
    at("2027-01-10T08:00:00")
    forgot(client, "sv01")
    at("2027-01-10T08:04:59")
    forgot(client, "sv01")
    assert len(sent(session)) == 1
    at("2027-01-10T08:05:00")
    forgot(client, "sv01")
    assert len(sent(session)) == 2


def test_expired_link_is_refused(client, session, monkeypatch):
    monkeypatch.setattr(security, "LINK_DAYS", -1)
    forgot(client, "sv01")
    refused(set_by_link(client, token_in(sent(session)[0])), 409, DEAD)


def test_link_and_session_tokens_are_not_interchangeable(client, session):
    user = UserDB(session).read_by_email("sv01@fit.test")
    refused(set_by_link(client, security.make_token(user.id)), 409, DEAD)
    refused(set_by_link(client, "khong.phai.token"), 409, DEAD)
    client.cookies.set(COOKIE, security.make_link(user.id, user.link_mark()))
    assert client.get("/api/auth/me").status_code == 401


def test_locked_account_cannot_use_its_link(client, session):
    forgot(client, "sv01")
    UserDB(session).read_by_email("sv01@fit.test").status = UserStatus.LOCKED
    session.flush()
    refused(set_by_link(client, token_in(sent(session)[0])), 403, "Tài khoản của bạn đã bị khóa.")


def test_password_needs_eight_characters(client, client_as, session):
    forgot(client, "sv01")
    token = token_in(sent(session)[0])
    refused(set_by_link(client, token, "bay-chu"), 422, SHORT)
    assert set_by_link(client, token, "tam-chu-").status_code == 204
    student = client_as("sv02")
    refused(student.put("/api/auth/password", json={"password": "bay-chu"}), 422, SHORT)
    assert student.put("/api/auth/password", json={"password": "tam-chu-"}).status_code == 204


def test_changed_password_replaces_the_old_one(client, client_as):
    assert client_as("gv01").put("/api/auth/password", json={"password": NEW}).status_code == 204
    assert login(client, "gv01", NEW).status_code == 200
    assert login(client, "gv01", PASSWORD).status_code == 401


def test_changing_a_password_needs_a_session(client):
    assert client.put("/api/auth/password", json={"password": NEW}).status_code == 401


def test_password_is_stored_hashed(client_as, session):
    client_as("gv01").put("/api/auth/password", json={"password": NEW})
    stored = UserDB(session).read_by_email("gv01@fit.test").password_hash
    assert stored.startswith("$argon2id$") and NEW not in stored


def test_setting_a_password_lifts_the_login_lock(client, session):
    for _ in range(5):
        login(client, "sv01", "sai-mat-khau")
    assert login(client, "sv01").status_code == 429
    forgot(client, "sv01")
    set_by_link(client, token_in(sent(session)[0]))
    assert login(client, "sv01", NEW).status_code == 200


def test_account_without_a_password_cannot_sign_in(client, session):
    for password in ("", PASSWORD):
        assert login(client, "sv20", password).status_code == 401
    forgot(client, "sv20")
    set_by_link(client, token_in(sent(session)[0]))
    assert login(client, "sv20", NEW).status_code == 200
