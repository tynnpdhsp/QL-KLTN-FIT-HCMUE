from collections.abc import Mapping

from sqlalchemy import Case, case, column, exists, select, table
from sqlalchemy.orm import DeclarativeBase, MappedColumn


class Base(DeclarativeBase):
    pass


def kind_of(
    key: str, own: MappedColumn[int], children: Mapping[str, str], default: str
) -> Case[str]:
    whens = []
    for name, kind in children.items():
        child = table(name, column(key))
        found = exists(select(1).select_from(child).where(child.c[key] == own.column))
        whens.append((found, kind))
    return case(*whens, else_=default)
