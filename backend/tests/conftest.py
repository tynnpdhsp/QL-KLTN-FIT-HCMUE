from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import make_url
from sqlalchemy.orm import Session

from app.config import settings

TEST_DATABASE = "kltn_test"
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


@pytest.fixture(scope="session")
def database(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    settings.storage_dir = tmp_path_factory.mktemp("storage")
    server = SERVER.set(drivername="postgresql").render_as_string(hide_password=False)
    with psycopg.connect(server, autocommit=True) as connection:
        connection.execute(f"DROP DATABASE IF EXISTS {TEST_DATABASE} WITH (FORCE)")
        connection.execute(f"CREATE DATABASE {TEST_DATABASE}")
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
