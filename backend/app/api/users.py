from fastapi import APIRouter, Response, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import AdminDep, SessionDep
from app.api.schemas import CategoryOut, Out, ReportOut
from app.business import roster
from app.business.period import DEFAULT_FILE_MB
from app.business.roster import Report, RosterKind
from app.business.status import RoleName
from app.business.user import Account, Lecturer, Student, Study, User, Work
from app.data.log import ActivityLogDB, EmailDB
from app.data.period import PeriodDB
from app.data.user import DepartmentDB, MajorDB, UserDB
from app.infrastructure import storage

router = APIRouter(prefix="/users", tags=["Tài khoản"])
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
FILE_NAMES = {RosterKind.STUDENT: "Danh_sach_SV.xlsx", RosterKind.LECTURER: "Danh_sach_GV.xlsx"}


class StudyIn(BaseModel):
    code: str = ""
    major_id: int | None = None
    course: str = ""
    class_name: str = ""
    program: str = ""


class WorkIn(BaseModel):
    title: str | None = None
    degree: str | None = None
    workplace: str | None = None
    department_id: int | None = None


class UserIn(BaseModel):
    name: str = ""
    email: str = ""
    roles: list[RoleName] = []
    student: StudyIn = StudyIn()
    lecturer: WorkIn = WorkIn()


class LockIn(BaseModel):
    locked: bool


class StudyOut(Out):
    code: str
    major: CategoryOut
    course: str
    class_name: str
    program: str


class WorkOut(Out):
    title: str | None
    degree: str | None
    workplace: str | None
    department: CategoryOut | None


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    phone: str | None
    roles: list[str]
    locked: bool
    activated: bool
    student: StudyOut | None
    lecturer: WorkOut | None


def show_study(user: User) -> StudyOut | None:
    return StudyOut.model_validate(user) if isinstance(user, Student) else None


def show_work(user: User) -> WorkOut | None:
    return WorkOut.model_validate(user) if isinstance(user, Lecturer) else None


def show(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        roles=[role.name for role in user.roles],
        locked=user.is_locked(),
        activated=user.is_activated(),
        student=show_study(user),
        lecturer=show_work(user),
    )


def read_account(body: UserIn, session: Session) -> Account:
    study, work = body.student, body.lecturer
    major = MajorDB(session).read(study.major_id) if study.major_id else None
    department = DepartmentDB(session).read(work.department_id) if work.department_id else None
    return Account(
        name=body.name,
        email=body.email,
        roles=UserDB(session).read_roles(body.roles),
        study=Study(study.code, major, study.course, study.class_name, study.program),
        work=Work(work.title, work.degree, work.workplace, department),
    )


def read_limit(session: Session) -> int:
    period = PeriodDB(session).find_current()
    return period.file_limit if period else DEFAULT_FILE_MB


@router.get("")
def read_users(user: AdminDep, session: SessionDep) -> list[UserOut]:
    return [show(item) for item in User.search(UserDB(session))]


@router.post("", status_code=201)
def add_user(body: UserIn, user: AdminDep, session: SessionDep) -> UserOut:
    account = read_account(body, session)
    return show(User.add(UserDB(session), EmailDB(session), account))


@router.get("/template")
def read_template(kind: RosterKind, user: AdminDep, session: SessionDep) -> Response:
    if kind == RosterKind.STUDENT:
        data = roster.build_student_file(MajorDB(session))
    else:
        data = roster.build_lecturer_file(DepartmentDB(session))
    headers = {"Content-Disposition": f'attachment; filename="{FILE_NAMES[kind]}"'}
    return Response(data, media_type=XLSX, headers=headers)


@router.post("/import", response_model=ReportOut)
def import_users(kind: RosterKind, file: UploadFile, user: AdminDep, session: SessionDep) -> Report:
    users, emails = UserDB(session), EmailDB(session)
    data, _ = storage.read(file, ["xlsx"], read_limit(session))
    if kind == RosterKind.STUDENT:
        return roster.add_students(users, emails, MajorDB(session), data)
    return roster.add_lecturers(users, emails, DepartmentDB(session), data)


@router.put("/{user_id}")
def edit_user(user_id: int, body: UserIn, user: AdminDep, session: SessionDep) -> UserOut:
    users, emails, logs = UserDB(session), EmailDB(session), ActivityLogDB(session)
    account = read_account(body, session)
    return show(users.read(user_id).edit(users, emails, logs, user, account))


@router.put("/{user_id}/lock")
def lock_user(user_id: int, body: LockIn, user: AdminDep, session: SessionDep) -> UserOut:
    users = UserDB(session)
    person = users.read(user_id)
    person.lock(users, ActivityLogDB(session), user, body.locked)
    return show(person)
