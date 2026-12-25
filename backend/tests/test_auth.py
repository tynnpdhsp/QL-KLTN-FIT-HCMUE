from typing import Annotated

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.api import auth
from app.api.deps import COOKIE, get_session, require
from app.business.status import RoleName, UserStatus
from app.business.user import User
from app.data.user import UserDB
from app.main import create_app
from sample.people import PASSWORD

ROLES = {
    "quantri": ["Quản trị"],
    "bcnkhoa": ["BCN Khoa"],
    "thukykhoa": ["Thư ký khoa"],
    "hotro": ["Hỗ trợ kỹ thuật"],
    "bm01": ["GV", "Bộ môn"],
    "gv01": ["GV"],
    "sv01": ["SV"],
}


@pytest.fixture(autouse=True)
def fresh_guard(monkeypatch):
    monkeypatch.setattr(auth, "guard", auth.security.LoginGuard())


def login(client, account, password=PASSWORD):
    return client.post(
        "/api/auth/login", json={"email": f"{account}@fit.test", "password": password}
    )


@pytest.mark.parametrize("account", ROLES)
def test_every_role_signs_in(client, account):
    reply = login(client, account)
    assert reply.status_code == 200
    assert reply.json()["roles"] == ROLES[account]
    assert client.get("/api/auth/me").json() == reply.json()


def test_cookie_is_hidden_from_scripts(client):
    header = login(client, "sv01").headers["set-cookie"]
    assert "HttpOnly" in header
    assert "SameSite=lax" in header


def test_wrong_password(client):
    reply = login(client, "sv01", "sai-mat-khau")
    assert reply.status_code == 401
    assert reply.json() == {"detail": "Email hoặc mật khẩu không đúng."}


def test_unknown_email_gets_the_same_answer(client):
    assert login(client, "khong-co").json() == {"detail": "Email hoặc mật khẩu không đúng."}


def test_locked_account(client, session):
    UserDB(session).read_by_email("sv01@fit.test").status = UserStatus.LOCKED
    session.flush()
    reply = login(client, "sv01")
    assert reply.status_code == 403
    assert reply.json() == {"detail": "Tài khoản của bạn đã bị khóa."}


def test_locking_ends_the_open_session(client_as, session):
    client = client_as("sv01")
    UserDB(session).read_by_email("sv01@fit.test").status = UserStatus.LOCKED
    session.flush()
    assert client.get("/api/auth/me").status_code == 401


def test_five_failures_lock_the_login(client):
    for _ in range(5):
        assert login(client, "sv01", "sai").status_code == 401
    reply = login(client, "sv01")
    assert reply.status_code == 429
    assert reply.json() == {"detail": "Bạn nhập sai 5 lần. Hãy thử lại sau 15 phút."}
    assert login(client, "sv02").status_code == 200


def test_signed_out_users_get_401(client):
    reply = client.get("/api/auth/me")
    assert reply.status_code == 401
    assert reply.json() == {"detail": "Bạn cần đăng nhập."}


def test_forged_token_gets_401(client):
    client.cookies.set(COOKIE, "khong.phai.token")
    assert client.get("/api/auth/me").status_code == 401


def test_logout(client):
    login(client, "sv01")
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_wrong_role_gets_403(client_as, session):
    app = create_app()

    @app.get("/api/thu")
    def only_admin(user: Annotated[User, Depends(require(RoleName.ADMIN))]) -> str:
        return user.name

    app.dependency_overrides[get_session] = lambda: session
    for account, status in (("quantri", 200), ("sv01", 403)):
        client = TestClient(app, cookies=client_as(account).cookies)
        assert client.get("/api/thu").status_code == status


@pytest.mark.parametrize(
    ("account", "member", "outline", "ballot"),
    [
        ("gv03", True, True, True),
        ("gv05", True, True, True),
        ("gv06", True, False, False),
        ("gv07", False, False, False),
        ("sv01", False, False, False),
    ],
)
def test_duties(client_as, account, member, outline, ballot):
    duties = client_as(account).get("/api/auth/me").json()["duties"]
    assert duties == {
        "outline_member": member,
        "outline_secretary": outline,
        "ballot_secretary": ballot,
    }
