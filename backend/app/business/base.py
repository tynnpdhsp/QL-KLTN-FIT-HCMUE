import json
from collections.abc import Mapping

from sqlalchemy import Case, Dialect, Text, TypeDecorator, case, column, exists, select, table
from sqlalchemy.orm import DeclarativeBase, MappedColumn


class Base(DeclarativeBase):
    pass


class TextList(TypeDecorator[list[str]]):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value: list[str] | None, dialect: Dialect) -> str | None:
        return None if value is None else json.dumps(value, ensure_ascii=False)

    def process_result_value(self, value: str | None, dialect: Dialect) -> list[str] | None:
        return None if value is None else json.loads(value)


def kind_of(
    key: str, own: MappedColumn[int], children: Mapping[str, str], default: str
) -> Case[str]:
    whens = []
    for name, kind in children.items():
        child = table(name, column(key))
        found = exists(select(1).select_from(child).where(child.c[key] == own.column))
        whens.append((found, kind))
    return case(*whens, else_=default)
