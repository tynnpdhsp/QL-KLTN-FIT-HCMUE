import time
from base64 import b64encode
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

TEST_DATABASE = "kltn_test"
RACE_DATABASE = "kltn_race"
SERVER = make_url(settings.database_url)
settings.database_url = SERVER.set(database=TEST_DATABASE).render_as_string(hide_password=False)
settings.smtp_host = ""

from app.api.deps import COOKIE, get_session  # noqa: E402
from app.business import clock  # noqa: E402
from app.data.user import UserDB  # noqa: E402
from app.infrastructure import security  # noqa: E402
from app.infrastructure.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from sample.__main__ import reset  # noqa: E402
from sample.load import load  # noqa: E402


def create_database(name: str, template: str = "template1") -> None:
    server = SERVER.set(drivername="postgresql").render_as_string(hide_password=False)
    with psycopg.connect(server, autocommit=True) as connection:
        connection.execute(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)")
        connection.execute(f"CREATE DATABASE {name} TEMPLATE {template}")


@pytest.fixture(scope="session")
def database(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    settings.storage_dir = tmp_path_factory.mktemp("storage")
    create_database(TEST_DATABASE)
    reset()
    with SessionLocal.begin() as session:
        load(session)
    yield
    engine.dispose()


@pytest.fixture
def session(database: None) -> Iterator[Session]:
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(
            connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        ) as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    def shared_session() -> Iterator[Session]:
        session.expire_all()
        with session.begin_nested():
            yield session

    app.dependency_overrides[get_session] = shared_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def client_as(client: TestClient, session: Session) -> Callable[[str], TestClient]:
    def sign_in(account: str) -> TestClient:
        user = UserDB(session).read_by_email(f"{account}@fit.test")
        assert user is not None
        signed_in = TestClient(app)
        signed_in.cookies.set(COOKIE, security.make_token(user.id))
        return signed_in

    return sign_in


@pytest.fixture
def at(monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    def set_time(value: str) -> None:
        monkeypatch.setattr(clock, "fixed", datetime.fromisoformat(value))

    return set_time


@pytest.fixture
def sample_file() -> Callable[[str], tuple[str, bytes]]:
    folder = Path(__file__).parents[1] / "sample" / "files"

    def read(name: str) -> tuple[str, bytes]:
        return name, (folder / name).read_bytes()

    return read


@pytest.fixture
def ink(sample_file: Callable[[str], tuple[str, bytes]]) -> str:
    return "data:image/png;base64," + b64encode(sample_file("chu_ky_1.png")[1]).decode()


class Race:
    """Hai lời gọi chạy trong hai transaction thật, trên một bản sao của CSDL kiểm thử."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.sessions = sessionmaker(engine, expire_on_commit=False)

    def sign_in(self, account: str) -> TestClient:
        with self.sessions() as session:
            user = UserDB(session).read_by_email(f"{account}@fit.test")
        client = TestClient(app)
        client.cookies.set(COOKIE, security.make_token(user.id))
        return client

    def count_blocked(self) -> int:
        with self.engine.connect() as connection:
            query = "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock'"
            return connection.scalar(text(query))

    def collide(self, lock: str, *calls: Callable[[], Response]) -> list[Response]:
        with self.engine.connect() as holder, ThreadPoolExecutor() as pool:
            holder.execute(text(lock))
            replies = [pool.submit(call) for call in calls]
            deadline = time.monotonic() + 10
            while self.count_blocked() < len(calls) and time.monotonic() < deadline:
                time.sleep(0.02)
            holder.rollback()
            return [reply.result(timeout=10) for reply in replies]


@pytest.fixture
def race(database: None) -> Iterator[Race]:
    engine.dispose()
    create_database(RACE_DATABASE, TEST_DATABASE)
    url = make_url(settings.database_url).set(database=RACE_DATABASE)
    twin = create_engine(url)
    race = Race(twin)

    def own_session() -> Iterator[Session]:
        with race.sessions.begin() as session:
            yield session

    app.dependency_overrides[get_session] = own_session
    yield race
    app.dependency_overrides.clear()
    twin.dispose()
