from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from secrets import token_urlsafe
from threading import Lock

from app.business.clock import now
from app.business.errors import Refused
from app.business.user import User
from app.infrastructure import storage

VALID_FOR = timedelta(minutes=10)
MAX_OPEN = 5
GONE = "Mã QR này không còn dùng được."


@dataclass
class PhoneSigning:
    owner_id: int
    name: str
    subject: str
    code: str = field(default_factory=lambda: token_urlsafe(16))
    expires_at: datetime = field(default_factory=lambda: now() + VALID_FOR)
    signature: str | None = None

    def is_expired(self) -> bool:
        return now() > self.expires_at


class SigningDesk:
    def __init__(self) -> None:
        self.signings: dict[str, PhoneSigning] = {}
        self.guard = Lock()

    def open(self, owner: User, subject: str) -> PhoneSigning:
        signing = PhoneSigning(owner.id, owner.name, subject)
        with self.guard:
            live = [item for item in self.signings.values() if not item.is_expired()]
            extra = [item for item in live if item.owner_id == owner.id][: 1 - MAX_OPEN]
            self.signings = {item.code: item for item in (*live, signing) if item not in extra}
        return signing

    def read(self, code: str) -> PhoneSigning:
        signing = self.signings.get(code)
        if signing is None or signing.is_expired():
            raise Refused(GONE)
        return signing

    def read_unused(self, code: str) -> PhoneSigning:
        signing = self.read(code)
        if signing.signature is not None:
            raise Refused(GONE)
        return signing

    def read_own(self, code: str, owner: User) -> PhoneSigning:
        signing = self.read(code)
        if signing.owner_id != owner.id:
            raise Refused(GONE)
        return signing

    def sign(self, code: str, signature: str | None) -> None:
        self.read_unused(code)
        storage.check_signature(signature)
        with self.guard:
            self.read_unused(code).signature = signature

    def close(self, code: str, owner: User) -> None:
        with self.guard:
            signing = self.signings.get(code)
            if signing and signing.owner_id == owner.id:
                del self.signings[code]
