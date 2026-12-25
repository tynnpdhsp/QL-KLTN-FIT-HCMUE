from pydantic import BaseModel, ConfigDict


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CategoryOut(Out):
    id: int
    name: str


class FailureOut(Out):
    row: int
    person: str
    reason: str


class ReportOut(Out):
    added: int
    failed: list[FailureOut]
