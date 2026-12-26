from io import BytesIO

import pytest
from docx import Document
from sqlalchemy import select

from app.business.log import ActivityLog, Email
from app.business.remuneration import Regulation, RegulationQuota
from app.business.status import RoleName, TopicStatus, UserStatus
from app.business.supervisor import Supervisor
from app.business.topic import Topic
from app.data.period import PeriodDB
from app.data.user import UserDB
from tests.test_forms import confirm, outline_waiting, signatures, states, waiting_of
from tests.test_registrations import MINE, attach, form_of, free_topic
from tests.test_topics import refused

CAPABLE = "Xác nhận SV đủ năng lực làm khóa luận."


def user_of(session, account):
    return UserDB(session).read_by_email(f"{account}@fit.test")


def invite(client, session, form_id, ink, account, **more):
    invited_id = user_of(session, account).id
    return confirm(client, form_id, ink, invited_id=invited_id, **more)


def guiding(client, form_id):
    return client.get(f"/api/forms/{form_id}").json()["content"]["guiding"]


def guides_of(session, account):
    enrollment = form_of(session, account).enrollment
    query = select(Supervisor).where(Supervisor.enrollment_id == enrollment.id)
    return {item.role: item.lecturer.email for item in session.scalars(query)}


def emails_to(session, account):
    query = select(Email).where(Email.recipient_id == user_of(session, account).id)
    return session.scalars(query.order_by(Email.id)).all()


def names(form):
    return [level["name"] for level in form["levels"]]


def printed_text(client, form_id):
    document = Document(BytesIO(client.get(f"/api/forms/{form_id}/files/completed").content))
    cells = [cell.text for row in document.tables[1].rows for cell in row.cells]
    paragraphs = "\n".join(paragraph.text for paragraph in document.paragraphs)
    return document, paragraphs, cells


def test_invited_lecturer_comes_before_the_department(client_as, session, ink):
    form = form_of(session, "sv04")
    reply = invite(client_as("gv01"), session, form.id, ink, "gv07", comment="Đồng ý hướng dẫn.")
    assert (reply.status_code, reply.json()["status"]) == (200, "Chờ GVHD phụ")
    assert names(reply.json()) == ["GVHD chính", "GVHD phụ", "Bộ môn", "BCN Khoa"]
    assert states(reply.json()) == ["agreed", "waiting", "next", "next"]
    assert guides_of(session, "sv04") == {"GVHD chính": "gv01@fit.test"}
    assert form.id in [item["id"] for item in waiting_of(client_as("gv07"))]
    assert form.id not in [item["id"] for item in waiting_of(client_as("bm01"))]
    [email] = emails_to(session, "gv07")
    assert email.subject == "Biểu mẫu chờ xác nhận: Phiếu đăng ký đề tài của Phạm Thùy Dương"
    assert "Trần Quốc Bảo mời bạn làm người hướng dẫn thứ hai." in email.body
    assert "Cấp tiếp theo là GVHD phụ." in emails_to(session, "sv04")[0].body
    assert emails_to(session, "bm01") == []


def test_five_signatures_when_there_are_two_supervisors(client_as, session, ink):
    form_id = form_of(session, "sv04").id
    invite(client_as("gv01"), session, form_id, ink, "gv07", comment="Tôi nhận SV này.")
    confirm(client_as("gv07"), form_id, ink, comment="Đồng ý cùng hướng dẫn.")
    both = {"GVHD chính": "gv01@fit.test", "GVHD phụ": "gv07@fit.test"}
    assert guides_of(session, "sv04") == both
    for account in ("bm01", "bcnkhoa"):
        assert confirm(client_as(account), form_id, ink).status_code == 200
    form = client_as("sv04").get(MINE).json()
    assert (form["status"], states(form)) == ("Hoàn thành", ["agreed"] * 4)
    assert [guide["name"] for guide in form["supervisors"]] == ["Trần Quốc Bảo", "Lâm Thế Vinh"]

    document, paragraphs, cells = printed_text(client_as("sv04"), form_id)
    assert len(document.inline_shapes) == 5
    assert "Trần Quốc Bảo; Lâm Thế Vinh" in paragraphs
    assert "Tôi nhận SV này." in cells[0] and "Đồng ý cùng hướng dẫn." in cells[0]
    assert "Trần Quốc Bảo" in cells[0] and "Lâm Thế Vinh" in cells[0]


def test_declined_invitation_goes_back_to_the_main_supervisor(client_as, session, ink):
    form = form_of(session, "sv04")
    author = client_as("sv04").get(MINE).json()["signature"]
    invite(client_as("gv01"), session, form.id, ink, "gv07", capable=True)
    declined = confirm(client_as("gv07"), form.id, ink, agree=False, comment="Tôi nhận đủ SV rồi.")
    assert (declined.status_code, declined.json()["status"]) == (200, "Chờ GVHD chính")

    seen = client_as("sv04").get(MINE).json()
    assert (names(seen), states(seen)) == (
        ["GVHD chính", "Bộ môn", "BCN Khoa"],
        ["waiting", "next", "next"],
    )
    assert signatures(seen) == [author, None, None, None]
    assert [guide["role"] for guide in seen["supervisors"]] == ["GVHD chính"]
    assert guides_of(session, "sv04") == {}
    assert client_as("gv07").get(f"/api/forms/{form.id}").status_code == 403
    message = "Biểu mẫu này đã được gửi."
    refused(client_as("sv04").post(f"{MINE}/submit", json={"signature": ink}), 409, message)
    body = {"topic_id": form.topic_id}
    reply = client_as("sv01").post("/api/registrations", json=body)
    refused(reply, 409, "Đề tài này đã có SV đăng ký.")

    email = emails_to(session, "gv01")[-1]
    line = "Lâm Thế Vinh không nhận lời hướng dẫn cùng bạn. Ý kiến: Tôi nhận đủ SV rồi."
    assert line in email.body and "đang chờ xác nhận ở cấp GVHD chính" in email.body
    email = emails_to(session, "sv04")[-1]
    assert email.subject == "Phiếu đăng ký đề tài: GVHD phụ không đồng ý"
    assert "Biểu mẫu trở lại GVHD chính, bạn không phải gửi lại." in email.body
    told = guiding(client_as("gv01"), form.id)
    assert told["declined"] == {"name": "Lâm Thế Vinh", "comment": "Tôi nhận đủ SV rồi."}
    assert (told["invited"], told["capable"]) == (None, True)


def test_main_supervisor_goes_on_alone_after_a_refusal(client_as, session, ink):
    form_id = form_of(session, "sv04").id
    author = client_as("sv04").get(MINE).json()["signature"]
    invite(client_as("gv01"), session, form_id, ink, "gv07")
    confirm(client_as("gv07"), form_id, ink, agree=False, comment="Tôi bận.")
    form = confirm(client_as("gv01"), form_id, ink, comment="Tôi hướng dẫn một mình.").json()
    assert (form["status"], states(form)) == ("Chờ Bộ môn", ["agreed", "waiting", "next"])
    assert form["levels"][0]["comment"] == "Tôi hướng dẫn một mình."
    assert signatures(form) == [author, ink, None, None]
    assert guides_of(session, "sv04") == {"GVHD chính": "gv01@fit.test"}
    for account in ("bm01", "bcnkhoa"):
        confirm(client_as(account), form_id, ink)
    done = client_as("sv04").get(MINE).json()
    assert (done["status"], signatures(done)) == ("Hoàn thành", [author, ink, ink, ink])
    document, _, cells = printed_text(client_as("sv04"), form_id)
    assert len(document.inline_shapes) == 4
    assert "Tôi bận." not in cells[0] and "Lâm Thế Vinh" not in cells[0]


def test_another_lecturer_is_invited_after_a_refusal(client_as, session, ink):
    form_id = form_of(session, "sv04").id
    invite(client_as("gv01"), session, form_id, ink, "gv07")
    confirm(client_as("gv07"), form_id, ink, agree=False, comment="Tôi bận.")
    assert invite(client_as("gv01"), session, form_id, ink, "gv05").json()["status"] == (
        "Chờ GVHD phụ"
    )
    assert guiding(client_as("gv05"), form_id)["declined"] is None
    form = confirm(client_as("gv05"), form_id, ink).json()
    assert (form["status"], states(form)) == ("Chờ Bộ môn", ["agreed", "agreed", "waiting", "next"])
    assert [level["person"] for level in form["levels"][:2]] == ["Trần Quốc Bảo", "Bùi Đức Trí"]


def test_main_supervisor_may_return_the_form_after_a_refusal(client_as, session, ink):
    form_id = form_of(session, "sv04").id
    invite(client_as("gv01"), session, form_id, ink, "gv07")
    confirm(client_as("gv07"), form_id, ink, agree=False, comment="Tôi bận.")
    form = confirm(client_as("gv01"), form_id, ink, agree=False, comment="Em đổi đề tài.").json()
    assert (form["status"], states(form)) == ("Không đồng ý", ["rejected", "next", "next"])
    assert form["levels"][0]["comment"] == "Em đổi đề tài."
    again = client_as("sv04").post(f"{MINE}/submit", json={"signature": ink}).json()
    assert (again["status"], states(again)) == ("Chờ GVHD chính", ["waiting", "next", "next"])


def test_refusing_an_invitation_needs_a_reason(client_as, session, ink):
    form_id = form_of(session, "sv21").id
    reply = confirm(client_as("gv07"), form_id, ink, agree=False)
    refused(reply, 422, "Hãy nhập ý kiến khi không đồng ý.")
    assert client_as("sv21").get(MINE).json()["status"] == "Chờ GVHD phụ"


def test_returned_form_keeps_the_choices_of_the_main_supervisor(client_as, session, ink):
    form_id = form_of(session, "sv04").id
    invite(client_as("gv01"), session, form_id, ink, "gv07", capable=True)
    confirm(client_as("gv07"), form_id, ink)
    form = confirm(client_as("bm01"), form_id, ink, agree=False, comment="Đề tài còn rộng.").json()
    assert states(form) == ["agreed", "agreed", "rejected", "next"]
    assert guides_of(session, "sv04") == {}

    again = client_as("sv04").post(f"{MINE}/submit", json={"signature": ink}).json()
    assert (again["status"], states(again)) == ("Chờ GVHD chính", ["waiting", *["next"] * 3])
    assert [level["note"] for level in again["levels"]] == [None] * 4
    chosen = guiding(client_as("gv01"), form_id)
    assert (chosen["capable"], chosen["invited"]["email"]) == (True, "gv07@fit.test")
    assert chosen["declined"] is None

    alone = confirm(client_as("gv01"), form_id, ink).json()
    assert (alone["status"], states(alone)) == ("Chờ Bộ môn", ["agreed", "waiting", "next"])
    assert alone["levels"][0]["note"] is None


def test_changing_the_topic_drops_the_invitation(client_as, session, ink):
    form = form_of(session, "sv21")
    confirm(client_as("gv07"), form.id, ink)
    confirm(client_as("bm03"), form.id, ink, agree=False, comment="Đề tài còn rộng.")
    changed = client_as("sv21").put(MINE, json={"topic_id": free_topic(session, "gv04").id})
    assert names(changed.json()) == ["GVHD chính", "Bộ môn", "BCN Khoa"]
    assert [guide["name"] for guide in changed.json()["supervisors"]] == ["Đặng Ngọc Lan"]
    assert (form.invited_lecturer_id, form.capable) == (None, None)


def test_who_can_be_invited(client_as, session, ink):
    form_id, lecturer = form_of(session, "sv04").id, client_as("gv01")
    reply = invite(lecturer, session, form_id, ink, "gv01")
    refused(reply, 422, "Bạn đã là GVHD chính của SV này.")
    for account in ("sv01", "bcnkhoa"):
        refused(invite(lecturer, session, form_id, ink, account), 404, "Không tìm thấy GV.")
    message = "GV này không còn dùng hệ thống nên không mời được."
    user_of(session, "gv05").status = UserStatus.LOCKED
    user_of(session, "gv06").roles = UserDB(session).read_roles([RoleName.DEAN])
    session.flush()
    for account in ("gv05", "gv06"):
        refused(invite(lecturer, session, form_id, ink, account), 422, message)
    assert client_as("sv04").get(MINE).json()["status"] == "Chờ GVHD chính"


def test_only_the_main_supervisor_invites(client_as, session, ink):
    form = invite(client_as("bm01"), session, form_of(session, "sv05").id, ink, "gv07").json()
    assert (form["status"], len(form["levels"])) == ("Chờ BCN Khoa", 3)
    form_id = form_of(session, "sv21").id
    form = invite(client_as("gv07"), session, form_id, ink, "gv05", capable=True).json()
    assert [guide["name"] for guide in form["supervisors"]] == ["Võ Thành Đạt", "Lâm Thế Vinh"]
    assert form["levels"][0]["note"] is None
    outline = outline_waiting(client_as("gv02"))
    form = invite(client_as("gv02"), session, outline["id"], ink, "gv07", capable=True).json()
    assert (form["status"], len(form["levels"])) == ("Chờ Bộ môn", 3)


def test_invitation_is_ignored_when_disagreeing(client_as, session, ink):
    form = form_of(session, "sv04")
    more = {"agree": False, "comment": "Em đổi đề tài.", "capable": True}
    reply = invite(client_as("gv01"), session, form.id, ink, "gv07", **more).json()
    assert (reply["status"], len(reply["levels"])) == ("Không đồng ý", 3)
    assert (form.invited_lecturer_id, form.capable) == (None, False)


def test_head_of_the_department_may_be_invited(client_as, session, ink):
    form_id = form_of(session, "sv04").id
    invite(client_as("gv01"), session, form_id, ink, "bm01")
    assert confirm(client_as("bm01"), form_id, ink).json()["status"] == "Chờ Bộ môn"
    form = confirm(client_as("bm01"), form_id, ink).json()
    assert (form["status"], states(form)) == ("Chờ BCN Khoa", ["agreed"] * 3 + ["waiting"])


def test_capability_is_written_on_the_form(client_as, session, ink):
    form_id = form_of(session, "sv04").id
    form = confirm(client_as("gv01"), form_id, ink, comment="Em học tốt.", capable=True).json()
    assert [level["note"] for level in form["levels"]] == [CAPABLE, None, None]
    log = session.scalars(select(ActivityLog)).one()
    assert log.content.endswith(f"GVHD chính: Đồng ý. Ý kiến: Em học tốt. {CAPABLE}")
    for account in ("bm01", "bcnkhoa"):
        confirm(client_as(account), form_id, ink)
    done = client_as("sv04").get(MINE).json()
    assert done["levels"][0]["note"] == CAPABLE
    _, _, cells = printed_text(client_as("sv04"), form_id)
    assert f"Em học tốt.\n{CAPABLE}" in cells[0]


def test_capability_is_left_out_unless_confirmed(client_as, session, ink):
    form_id = form_of(session, "sv04").id
    for account in ("gv01", "bm01", "bcnkhoa"):
        confirm(client_as(account), form_id, ink)
    assert form_of(session, "sv04").capable is False
    assert client_as("sv04").get(MINE).json()["levels"][0]["note"] is None
    _, _, cells = printed_text(client_as("sv04"), form_id)
    assert CAPABLE not in cells[0]


def loads(client, form_id):
    told = guiding(client, form_id)
    return told["quota"], told["alone"], told["shared"]


def test_lecturer_over_the_limit_is_warned_but_may_agree(client_as, session, ink):
    form_id = form_of(session, "sv22").id
    assert loads(client_as("gv02"), form_id) == (5, 6, 5.5)
    assert confirm(client_as("gv02"), form_id, ink).json()["status"] == "Chờ Bộ môn"
    notes = [card["note"] for card in client_as("gv02").get("/api/home").json()["cards"]]
    assert "tính 6 trên mức tối đa 5 SV" in notes


def test_limit_follows_the_academic_title(client_as, session):
    assert loads(client_as("gv01"), form_of(session, "sv04").id) == (9, 6.5, 6)


def test_shared_students_count_half(client_as, session, sample_file, ink):
    lecturer, period = user_of(session, "gv05"), PeriodDB(session).current()
    for account in ("sv01", "sv02"):
        topic = Topic(
            title=f"Đề tài của {account}",
            description="Mô tả.",
            status=TopicStatus.APPROVED,
            period=period,
            lecturer=lecturer,
            department=lecturer.department,
        )
        session.add(topic)
        session.flush()
        student = client_as(account)
        student.post("/api/registrations", json={"topic_id": topic.id})
        attach(student, sample_file("bang_diem.pdf"))
        form = student.post(f"{MINE}/submit", json={"signature": ink}).json()
        confirm(client_as("gv05"), form["id"], ink)

    first = form_of(session, "sv04").id
    invite(client_as("gv01"), session, first, ink, "gv05")
    assert loads(client_as("gv05"), first) == (3, 3.5, 3)
    confirm(client_as("gv05"), first, ink)

    student = client_as("sv03")
    attach(student, sample_file("bang_diem.pdf"))
    second = student.post(f"{MINE}/submit", json={"signature": ink}).json()["id"]
    invite(client_as("gv01"), session, second, ink, "gv05")
    assert loads(client_as("gv05"), second) == (3, 4, 3.5)


def test_pending_invitation_already_counts_half(client_as):
    [card] = [
        card
        for card in client_as("gv03").get("/api/home").json()["cards"]
        if card["label"] == "SV đang hướng dẫn"
    ]
    assert (card["value"], card["note"]) == (3, "tính 2,5 trên mức tối đa 3 SV")


def test_no_limit_before_the_regulation_is_set(client_as, session):
    for kind in (RegulationQuota, Regulation):
        for item in session.scalars(select(kind)):
            session.delete(item)
        session.flush()
    assert loads(client_as("gv02"), form_of(session, "sv22").id) == (None, 6, 5.5)


def test_only_the_waited_supervisor_reads_the_load(client_as, session, ink):
    form_id = form_of(session, "sv21").id
    assert guiding(client_as("gv07"), form_id)["quota"] == 3
    for account in ("gv03", "bm03", "bcnkhoa", "quantri", "sv21"):
        assert guiding(client_as(account), form_id) is None
    confirm(client_as("gv07"), form_id, ink)
    assert guiding(client_as("bm03"), form_id) is None


def test_invited_lecturer_reads_the_form_and_the_transcript(client_as, session):
    path = f"/api/forms/{form_of(session, 'sv21').id}"
    for account, status in (("gv07", 200), ("gv05", 403), ("bm01", 403)):
        assert client_as(account).get(path).status_code == status
        assert client_as(account).get(f"{path}/files/transcript").status_code == status


def test_lecturers_to_choose_from(client_as, session):
    listed = client_as("gv01").get("/api/lecturers").json()
    assert len(listed) == 11
    order = ["Nguyễn Thị Mai Anh", "Trần Quốc Bảo", "Lâm Thế Vinh", "Hoàng Kim Yến"]
    assert [item["name"] for item in listed if item["name"] in order] == order
    outside = next(item for item in listed if item["email"] == "gv07@fit.test")
    assert outside == {
        "id": outside["id"],
        "name": "Lâm Thế Vinh",
        "email": "gv07@fit.test",
        "title": None,
        "degree": "Thạc sĩ",
        "workplace": "Công ty Cổ phần Phần mềm Sao Mai",
        "department": None,
    }
    user_of(session, "gv07").status = UserStatus.LOCKED
    session.flush()
    listed = client_as("quantri").get("/api/lecturers").json()
    assert "gv07@fit.test" not in [item["email"] for item in listed]


@pytest.mark.parametrize("account", ["sv01", "bcnkhoa", "hotro"])
def test_others_do_not_list_lecturers(client_as, account):
    assert client_as(account).get("/api/lecturers").status_code == 403
