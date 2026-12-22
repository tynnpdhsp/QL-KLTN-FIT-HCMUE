from io import BytesIO

import pytest
from fastapi import UploadFile
from sqlalchemy import select

from app.business.errors import Invalid, Missing, Refused
from app.business.log import ActivityLog, Email
from app.business.status import DeadlineName, EmailStatus
from app.business.topic import Topic
from app.data.log import ActivityLogDB, EmailDB
from app.data.period import DeadlineDB, EnrollmentDB, PeriodDB
from app.data.supervisor import SupervisorDB
from app.data.topic import TopicDB
from app.data.user import UserDB
from app.infrastructure import storage


def upload(name: str, data: bytes) -> UploadFile:
    return UploadFile(BytesIO(data), filename=name)


@pytest.mark.parametrize("name", ["de_cuong.docx", "de_cuong.pdf", "chu_ky_1.png"])
def test_genuine_files_are_saved(database, sample_file, name):
    key = storage.save(upload(*sample_file(name)), ["docx", "pdf", "png"], 20)
    assert storage.path_of(key).read_bytes() == sample_file(name)[1]


def test_renamed_file_is_refused(sample_file):
    with pytest.raises(Invalid, match=r"Tệp không đúng định dạng \.docx\."):
        storage.save(upload("de_cuong.docx", sample_file("de_cuong.pdf")[1]), ["docx"], 20)


def test_other_extension_is_refused(sample_file):
    with pytest.raises(Invalid, match=r"Tệp không đúng định dạng \.pdf, \.jpg, \.png\."):
        storage.save(upload(*sample_file("de_cuong.docx")), ["pdf", "jpg", "png"], 20)


def test_big_file_is_refused():
    data = b"%PDF-" + bytes(storage.MB)
    with pytest.raises(Invalid, match="Tệp lớn hơn giới hạn 1 MB của đợt."):
        storage.save(upload("a.pdf", data), ["pdf"], 1)


def test_keys_cannot_leave_the_storage_folder(database):
    with pytest.raises(Missing):
        storage.path_of("../../../../etc/hostname")


def test_current_period_is_the_earliest_open_one(session):
    assert PeriodDB(session).current().year == "2026 – 2027"


def test_no_open_period(session):
    PeriodDB(session).current().ended_on = PeriodDB(session).current().deadlines[0].due_at.date()
    session.flush()
    with pytest.raises(Refused, match="Chưa có đợt khóa luận đang mở."):
        PeriodDB(session).current()


def test_student_outside_the_period(session):
    old_student = UserDB(session).read_by_email("cu01@fit.test")
    with pytest.raises(Refused, match="Bạn chưa có trong đợt khóa luận này."):
        EnrollmentDB(session).read_of(PeriodDB(session).current(), old_student)


def test_thesis_deadline_of_each_round(session):
    period = PeriodDB(session).current()
    first, second = (
        DeadlineDB(session).read_one(period, DeadlineName.THESIS, item) for item in period.rounds
    )
    assert first.due_at < second.due_at


def test_only_active_registrations_hold_a_topic(session):
    topics = TopicDB(session)
    held = topics.registered_ids(PeriodDB(session).current())
    for account, expected in (("sv03", False), ("sv04", True), ("sv07", False), ("sv08", True)):
        student = UserDB(session).read_by_email(f"{account}@fit.test")
        enrollment = EnrollmentDB(session).read_of(PeriodDB(session).current(), student)
        topic: Topic = enrollment.registration.topic
        assert topics.has_registration(topic) is expected
        assert (topic.id in held) is expected


def test_main_supervisor_comes_first(session):
    student = UserDB(session).read_by_email("sv17@fit.test")
    enrollment = EnrollmentDB(session).read_of(PeriodDB(session).current(), student)
    roles = [item.role for item in SupervisorDB(session).read_list(enrollment)]
    assert roles == ["GVHD chính", "GVHD phụ"]


def test_email_and_log_are_recorded(session):
    user = UserDB(session).read_by_email("sv01@fit.test")
    Email.send(EmailDB(session), user, "Tiêu đề", "Nội dung")
    ActivityLog.write(ActivityLogDB(session), user, "Ký", "Mẫu 1")
    email = session.scalars(select(Email)).one()
    assert (email.recipient_id, email.status) == (user.id, EmailStatus.WAITING)
    assert session.scalars(select(ActivityLog)).one().content == "Mẫu 1"
