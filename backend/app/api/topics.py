from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import SessionDep, require
from app.api.schemas import DepartmentOut, Out
from app.business.errors import Forbidden
from app.business.status import RoleName
from app.business.topic import Topic
from app.business.user import Department, Lecturer, Student, User
from app.data.period import EnrollmentDB, PeriodDB
from app.data.topic import TopicDB
from app.data.user import DepartmentDB

router = APIRouter(prefix="/topics", tags=["Đề tài"])


def get_department(user: Annotated[Lecturer, Depends(require(RoleName.DEPARTMENT))]) -> Department:
    if user.department is None:
        raise Forbidden
    return user.department


LecturerDep = Annotated[Lecturer, Depends(require(RoleName.LECTURER))]
StudentDep = Annotated[Student, Depends(require(RoleName.STUDENT))]
DepartmentDep = Annotated[Department, Depends(get_department)]


class TopicIn(BaseModel):
    title: str = ""
    description: str = ""


class NewTopic(TopicIn):
    department_id: int | None = None
    student_id: int | None = None


class ReviewIn(BaseModel):
    approve: bool
    comment: str | None = None


class LecturerOut(Out):
    id: int
    name: str
    email: str


class StudentOut(Out):
    id: int
    code: str
    name: str


class TopicOut(Out):
    id: int
    title: str
    description: str
    status: str
    comment: str | None
    taken: bool = False
    department: DepartmentOut
    lecturer: LecturerOut
    student: StudentOut | None


class RegistrationBrief(Out):
    topic_id: int
    status: str


class OpenTopics(BaseModel):
    topics: list[TopicOut]
    registration: RegistrationBrief | None


def show(topic: Topic, taken: bool) -> TopicOut:
    return TopicOut.model_validate(topic).model_copy(update={"taken": taken})


def show_list(viewer: User | Department, session: Session) -> list[TopicOut]:
    period = PeriodDB(session).current()
    topics = TopicDB(session)
    taken = topics.registered_ids(period)
    return [show(topic, topic.id in taken) for topic in Topic.search(topics, period, viewer)]


def read_own(topic_id: int, user: Lecturer, topics: TopicDB) -> Topic:
    topic = topics.read(topic_id)
    if topic.lecturer_id != user.id:
        raise Forbidden
    return topic


@router.get("/mine")
def read_mine(user: LecturerDep, session: SessionDep) -> list[TopicOut]:
    return show_list(user, session)


@router.get("/students", response_model=list[StudentOut])
def read_students(user: LecturerDep, session: SessionDep) -> Sequence[Student]:
    return TopicDB(session).read_free_students(PeriodDB(session).current())


@router.get("/reviews")
def read_reviews(department: DepartmentDep, session: SessionDep) -> list[TopicOut]:
    return show_list(department, session)


@router.get("/open")
def read_open(user: StudentDep, session: SessionDep) -> OpenTopics:
    enrollment = EnrollmentDB(session).read_of(PeriodDB(session).current(), user)
    registration = enrollment.registration
    return OpenTopics(
        topics=show_list(user, session),
        registration=RegistrationBrief.model_validate(registration) if registration else None,
    )


@router.post("", status_code=201)
def add_topic(body: NewTopic, user: LecturerDep, session: SessionDep) -> TopicOut:
    departments = DepartmentDB(session).read_list()
    topic = Topic(
        title=body.title,
        description=body.description,
        period=PeriodDB(session).current(),
        lecturer=user,
        department=next((item for item in departments if item.id == body.department_id), None),
        student_id=body.student_id,
    )
    Topic.add(TopicDB(session), topic)
    return show(topic, taken=False)


@router.put("/{topic_id}")
def edit_topic(topic_id: int, body: TopicIn, user: LecturerDep, session: SessionDep) -> TopicOut:
    topics = TopicDB(session)
    topic = read_own(topic_id, user, topics)
    topic.edit(topics, body.title, body.description)
    return show(topic, taken=False)


@router.post("/{topic_id}/resubmit")
def resubmit_topic(topic_id: int, user: LecturerDep, session: SessionDep) -> TopicOut:
    topics = TopicDB(session)
    topic = read_own(topic_id, user, topics)
    topic.resubmit(topics)
    return show(topic, topics.has_registration(topic))


@router.delete("/{topic_id}", status_code=204)
def withdraw_topic(topic_id: int, user: LecturerDep, session: SessionDep) -> None:
    topics = TopicDB(session)
    read_own(topic_id, user, topics).withdraw(topics)


@router.post("/{topic_id}/review")
def review_topic(
    topic_id: int, body: ReviewIn, department: DepartmentDep, session: SessionDep
) -> TopicOut:
    topics = TopicDB(session)
    topic = topics.read(topic_id)
    if topic.department_id != department.id:
        raise Forbidden
    topic.review(topics, body.approve, body.comment)
    return show(topic, topics.has_registration(topic))
