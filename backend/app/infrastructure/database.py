from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import ROOT, settings

SCRIPTS = ("schema.sql", "constraints.sql", "comments.sql")

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def run_sql(*statements: str) -> None:
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        database = connection.connection.driver_connection
        for statement in statements:
            database.execute(statement)


def create_tables() -> None:
    folder = ROOT / "database"
    run_sql(*((folder / name).read_text(encoding="utf-8") for name in SCRIPTS))
