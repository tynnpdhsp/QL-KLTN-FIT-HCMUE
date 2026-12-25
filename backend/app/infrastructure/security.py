from datetime import UTC, datetime, timedelta
from hashlib import sha256
from time import monotonic

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import settings

ALGORITHM = "HS256"
SESSION_HOURS = 8
LINK_DAYS = 7
LINK = "password"

hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return hasher.hash(password)


def check_password(password_hash: str, password: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def make_token(user_id: int) -> str:
    expires = datetime.now(UTC) + timedelta(hours=SESSION_HOURS)
    return jwt.encode({"sub": str(user_id), "exp": expires}, settings.secret_key, ALGORITHM)


def read_token(token: str) -> int | None:
    try:
        return int(jwt.decode(token, settings.secret_key, [ALGORITHM])["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None


def make_mark(*parts: str) -> str:
    return sha256("\n".join(parts).encode()).hexdigest()[:16]


def make_link(user_id: int, mark: str) -> str:
    expires = datetime.now(UTC) + timedelta(days=LINK_DAYS)
    claims = {"sub": str(user_id), "aud": LINK, "mark": mark, "exp": expires}
    return jwt.encode(claims, settings.secret_key, ALGORITHM)


def read_link(token: str) -> tuple[int, str] | None:
    try:
        claims = jwt.decode(token, settings.secret_key, [ALGORITHM], audience=LINK)
        return int(claims["sub"]), claims["mark"]
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None


class LoginGuard:
    MAX_FAILURES = 5
    LOCK_SECONDS = 15 * 60

    def __init__(self) -> None:
        self.failures: dict[str, tuple[int, float]] = {}

    def is_locked(self, email: str) -> bool:
        count, last = self.failures.get(email, (0, 0.0))
        return count >= self.MAX_FAILURES and monotonic() - last < self.LOCK_SECONDS

    def fail(self, email: str) -> None:
        count, _ = self.failures.get(email, (0, 0.0))
        self.failures[email] = (count % self.MAX_FAILURES + 1, monotonic())

    def clear(self, email: str) -> None:
        self.failures.pop(email, None)
