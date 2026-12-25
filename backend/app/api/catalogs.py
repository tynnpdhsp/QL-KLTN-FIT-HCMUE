from collections.abc import Sequence

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import AdminDep, SessionDep, UserDep
from app.api.schemas import CategoryOut
from app.business.user import Department, Major
from app.data.user import DepartmentDB, MajorDB

router = APIRouter(tags=["Danh mục"])


class CategoryIn(BaseModel):
    name: str = ""


@router.get("/majors", response_model=list[CategoryOut])
def read_majors(user: AdminDep, session: SessionDep) -> Sequence[Major]:
    return MajorDB(session).read_list()


@router.post("/majors", status_code=201, response_model=CategoryOut)
def add_major(body: CategoryIn, user: AdminDep, session: SessionDep) -> Major:
    return Major.add(MajorDB(session), body.name)


@router.put("/majors/{major_id}", response_model=CategoryOut)
def rename_major(major_id: int, body: CategoryIn, user: AdminDep, session: SessionDep) -> Major:
    majors = MajorDB(session)
    major = majors.read(major_id)
    major.rename(majors, body.name)
    return major


@router.get("/departments", response_model=list[CategoryOut])
def read_departments(user: UserDep, session: SessionDep) -> Sequence[Department]:
    return DepartmentDB(session).read_list()


@router.post("/departments", status_code=201, response_model=CategoryOut)
def add_department(body: CategoryIn, user: AdminDep, session: SessionDep) -> Department:
    return Department.add(DepartmentDB(session), body.name)


@router.put("/departments/{department_id}", response_model=CategoryOut)
def rename_department(
    department_id: int, body: CategoryIn, user: AdminDep, session: SessionDep
) -> Department:
    departments = DepartmentDB(session)
    department = departments.read(department_id)
    department.rename(departments, body.name)
    return department
