from io import BytesIO
from os import urandom
from unicodedata import normalize
from zipfile import ZipFile

import pytest
from openpyxl import Workbook, load_workbook

from app.business.roster import LECTURER_COLUMNS, STUDENT_COLUMNS
from app.config import settings
from app.data.period import PeriodDB
from app.data.user import UserDB
from app.setup import DEPARTMENTS, MAJORS
from tests.test_passwords import sent
from tests.test_topics import refused
from tests.test_users import find

SV, GV = "/api/users/import?kind=student", "/api/users/import?kind=lecturer"
ADVICE = "Hãy dùng tệp mẫu của hệ thống."


@pytest.fixture
def admin(client_as):
    return client_as("quantri")


@pytest.fixture
def period_path(session):
    return f"/api/periods/{PeriodDB(session).current().id}/students"


def student(number, **changes):
    row = {
        "Họ và tên": f"Trần Thị Số {number}",
        "Mã số SV": f"50.01.104.{number:03}",
        "Email": f"moi{number}@fit.test",
        "Ngành": "Công nghệ Thông tin",
        "Khóa": 50,
        "Lớp": "50.01.CNTTA",
        "Hệ đào tạo": "Chính quy",
    }
    return [{**row, **changes}[name] for name in STUDENT_COLUMNS]


def lecturer(number, **changes):
    row = {
        "Họ và tên": f"Lê Văn Số {number}",
        "Email": f"giangvien{number}@fit.test",
        "Bộ môn": "Khoa học Máy tính",
        "Học hàm": None,
        "Học vị": "Tiến sĩ",
        "Đơn vị công tác": None,
    }
    return [{**row, **changes}[name] for name in LECTURER_COLUMNS]


def workbook(*rows, head=STUDENT_COLUMNS):
    book = Workbook()
    for row in (head, *rows):
        book.active.append(list(row))
    return data_of(book)


def data_of(book):
    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def send(client, path, data, name="danh_sach.xlsx"):
    return client.post(path, files={"file": (name, data)})


def template(admin, kind):
    reply = admin.get(f"/api/users/template?kind={kind}")
    assert reply.status_code == 200
    return reply, load_workbook(BytesIO(reply.content))


def test_template_lists_the_current_catalog(admin):
    admin.post("/api/majors", json={"name": "An toàn thông tin"})
    reply, book = template(admin, "student")
    assert 'filename="Danh_sach_SV.xlsx"' in reply.headers["content-disposition"]
    sheet = book.worksheets[0]
    assert [cell.value for cell in sheet[1]] == list(STUDENT_COLUMNS)
    assert sheet.max_row == 1
    [rule] = sheet.data_validations.dataValidation
    assert (str(rule.sqref), rule.formula1) == ("D2:D1000", "'Danh mục'!$A$2:$A$5")
    majors = [cell.value for cell in book["Danh mục"]["A"]]
    assert majors == [
        "Ngành",
        "Sư phạm Tin học",
        "Công nghệ Thông tin",
        "Công nghệ Giáo dục",
        "An toàn thông tin",
    ]


def test_lecturer_template_offers_departments_and_degrees(admin):
    _, book = template(admin, "lecturer")
    assert [cell.value for cell in book.worksheets[0][1]] == list(LECTURER_COLUMNS)
    columns = [[cell.value for cell in column if cell.value] for column in book["Danh mục"].columns]
    assert [column[0] for column in columns] == ["Bộ môn", "Học hàm", "Học vị"]
    assert columns[1:] == [["Học hàm", "Phó giáo sư", "Giáo sư"], ["Học vị", "Thạc sĩ", "Tiến sĩ"]]


def test_one_filled_template_makes_accounts_and_enrolls_them(admin, period_path):
    _, book = template(admin, "student")
    for number in (1, 2, 3):
        book.worksheets[0].append(student(number))
    data = data_of(book)
    assert send(admin, SV, data).json() == {"added": 3, "failed": []}
    assert send(admin, f"{period_path}/import", data).json() == {"added": 3, "failed": []}
    codes = [item["code"] for item in admin.get(period_path).json()]
    assert codes[-3:] == ["50.01.104.001", "50.01.104.002", "50.01.104.003"]


def test_thirty_students_get_accounts_with_the_right_details(admin, session):
    rows = [student(number) for number in range(1, 31)]
    assert send(admin, SV, workbook(*rows)).json() == {"added": 30, "failed": []}
    created = find(admin, "moi7@fit.test")
    assert (created["name"], created["roles"]) == ("Trần Thị Số 7", ["SV"])
    assert created["student"] == {
        "code": "50.01.104.007",
        "major": {"id": 2, "name": "Công nghệ Thông tin"},
        "course": "50",
        "class_name": "50.01.CNTTA",
        "program": "Chính quy",
    }
    assert len({email.recipient_id for email in sent(session)}) == 30


def test_lecturers_who_have_accounts_are_reported(admin, session):
    rows = [lecturer(number) for number in range(1, 9)]
    rows.insert(2, lecturer(20, Email="GV01@fit.test"))
    rows.append(lecturer(21, Email="bm02@fit.test"))
    before = len(admin.get("/api/users").json())
    reason = "Email này đã có tài khoản."
    assert send(admin, GV, workbook(*rows, head=LECTURER_COLUMNS)).json() == {
        "added": 8,
        "failed": [
            {"row": 4, "person": "Lê Văn Số 20", "reason": reason},
            {"row": 11, "person": "Lê Văn Số 21", "reason": reason},
        ],
    }
    assert len(admin.get("/api/users").json()) == before + 8
    created = find(admin, "giangvien3@fit.test")
    assert (created["roles"], created["lecturer"]) == (
        ["GV"],
        {
            "title": None,
            "degree": "Tiến sĩ",
            "workplace": None,
            "department": {"id": 1, "name": "Khoa học Máy tính"},
        },
    )
    assert len(sent(session)) == 8


@pytest.mark.parametrize(
    ("changes", "person", "reason"),
    [
        ({"Họ và tên": None}, "50.01.104.002", "Hãy nhập họ và tên."),
        ({"Email": None}, "Trần Thị Số 2", "Hãy nhập email."),
        ({"Email": "moi2 fit.test"}, "Trần Thị Số 2", "Email không hợp lệ."),
        ({"Email": "moi1@fit.test"}, "Trần Thị Số 2", "Email này đã có tài khoản."),
        ({"Mã số SV": None}, "Trần Thị Số 2", "Hãy nhập mã số SV."),
        ({"Mã số SV": "50.01.104.001"}, "Trần Thị Số 2", "Mã số SV này đã có tài khoản."),
        ({"Ngành": None}, "Trần Thị Số 2", "Hãy chọn ngành."),
        ({"Ngành": "Toán học"}, "Trần Thị Số 2", "Không có ngành “Toán học” trong danh mục."),
        ({"Khóa": None}, "Trần Thị Số 2", "Hãy nhập khóa."),
        ({"Lớp": "a" * 21}, "Trần Thị Số 2", "Lớp dài tối đa 20 ký tự."),
        ({"Hệ đào tạo": None}, "Trần Thị Số 2", "Hãy nhập hệ đào tạo."),
    ],
)
def test_wrong_row_is_named_and_the_others_are_added(admin, session, changes, person, reason):
    data = workbook(student(1), student(2, **changes), student(3))
    failed = [{"row": 3, "person": person, "reason": reason}]
    assert send(admin, SV, data).json() == {"added": 2, "failed": failed}
    assert len(sent(session)) == 2


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        (
            {"Bộ môn": None},
            "Hãy nhập bộ môn. GV ngoài trường thì tạo từng tài khoản.",
        ),
        ({"Bộ môn": "Toán"}, "Không có bộ môn “Toán” trong danh mục."),
        ({"Học vị": "Kỹ sư"}, "Học vị phải là Thạc sĩ hoặc Tiến sĩ."),
        ({"Học hàm": "Tiến sĩ"}, "Học hàm phải là Phó giáo sư hoặc Giáo sư."),
    ],
)
def test_wrong_lecturer_rows(admin, changes, reason):
    data = workbook(lecturer(1, **changes), lecturer(2), head=LECTURER_COLUMNS)
    failed = [{"row": 2, "person": "Lê Văn Số 1", "reason": reason}]
    assert send(admin, GV, data).json() == {"added": 1, "failed": failed}


def test_messy_sheet_is_still_read(admin):
    head = ["Ghi chú", " EMAIL ", "Lớp", "mã số  sv", "Hệ đào tạo", "Khóa", "Ngành", "Họ và tên"]
    blank, major = [None] * 8, "công nghệ  thông tin"
    first = [None, "moi1@fit.test", "50A", 5001104001, "Chính quy", "50", major, "An"]
    second = ["cũ", " Moi2@fit.test", "50A", 5001104002.0, "Chính quy", 50.0, MAJORS[0], "Bi"]
    data = workbook(blank, first, blank, second, ["", " "], head=head)
    assert send(admin, SV, data).json() == {"added": 2, "failed": []}
    created = find(admin, "moi2@fit.test")["student"]
    assert (created["code"], created["course"]) == ("5001104002", "50")
    assert created["major"]["name"] == "Sư phạm Tin học"
    assert find(admin, "moi1@fit.test")["student"]["major"]["name"] == "Công nghệ Thông tin"


def test_row_numbers_count_blank_rows(admin):
    data = workbook([None] * 7, student(1, Email="sai"), [None] * 7, student(2, Lớp=None))
    assert [item["row"] for item in send(admin, SV, data).json()["failed"]] == [3, 5]


def test_decomposed_letters_and_spelling_variants(admin):
    changes = {"Bộ môn": normalize("NFD", DEPARTMENTS[0]), "Học vị": "thạc sỹ"}
    data = workbook(lecturer(1, **changes), head=LECTURER_COLUMNS)
    assert send(admin, GV, data).json()["added"] == 1
    assert find(admin, "giangvien1@fit.test")["lecturer"]["degree"] == "Thạc sĩ"


@pytest.mark.parametrize(
    ("data", "name", "message"),
    [
        (b"Ho ten,Email", "danh_sach.csv", "Tệp không đúng định dạng .xlsx."),
        (b"Ho ten,Email", "danh_sach.xlsx", "Tệp không đúng định dạng .xlsx."),
        (workbook(), "danh_sach.xlsx", "Tệp chưa có dòng nào để thêm."),
        (workbook([None, " "]), "danh_sach.xlsx", "Tệp chưa có dòng nào để thêm."),
        (
            workbook(["An"], head=["Họ và tên"]),
            "danh_sach.xlsx",
            f"Tệp thiếu cột Mã số SV, Email, Ngành, Khóa, Lớp, Hệ đào tạo. {ADVICE}",
        ),
        (data_of(Workbook()), "danh_sach.xlsx", f"Không đọc được tệp. {ADVICE}"),
    ],
)
def test_unusable_files_are_refused(admin, session, data, name, message):
    refused(send(admin, SV, data, name), 422, message)
    assert sent(session) == []


def test_word_file_with_another_name_is_refused(admin, sample_file):
    data = sample_file("de_cuong.docx")[1]
    refused(send(admin, SV, data), 422, "Tệp không đúng định dạng .xlsx.")


def test_size_limit_comes_from_the_period(admin, session, period_path):
    PeriodDB(session).current().max_file_mb = 1
    session.flush()
    small = workbook(student(1))
    buffer = BytesIO(small)
    with ZipFile(buffer, "a") as archive:
        archive.writestr("xl/media/anh.png", urandom(1024 * 1024))
    for path in (SV, f"{period_path}/import"):
        assert send(admin, path, small).json()["added"] == 1
        refused(send(admin, path, buffer.getvalue()), 422, "Tệp lớn hơn giới hạn 1 MB của đợt.")


def test_only_wrong_rows_stay_out_of_the_period(admin, period_path):
    send(admin, SV, workbook(*[student(number) for number in range(1, 29)]))
    rows = [student(number) for number in range(1, 29)]
    rows.insert(4, student(99))
    rows.append(student(0, **{"Mã số SV": "49.01.104.901"}))
    before = len(admin.get(period_path).json())
    assert send(admin, f"{period_path}/import", workbook(*rows)).json() == {
        "added": 28,
        "failed": [
            {"row": 6, "person": "Trần Thị Số 99", "reason": "SV chưa có tài khoản."},
            {"row": 31, "person": "Trần Thị Số 0", "reason": "SV đã có trong đợt."},
        ],
    }
    assert len(admin.get(period_path).json()) == before + 28


def test_period_only_needs_the_codes(admin, period_path):
    data = workbook(["49.01.104.919"], ["49.01.104.919"], head=["Mã số SV"])
    failed = [{"row": 3, "person": "49.01.104.919", "reason": "SV đã có trong đợt."}]
    reply = send(admin, f"{period_path}/import", data)
    assert reply.json() == {"added": 1, "failed": failed}
    data = workbook([None, "An"], head=["Mã số SV", "Họ và tên"])
    failed = [{"row": 2, "person": "An", "reason": "Hãy nhập mã số SV."}]
    assert send(admin, f"{period_path}/import", data).json() == {"added": 0, "failed": failed}


def test_ended_period_takes_no_list(admin, session):
    old = next(item for item in PeriodDB(session).read_list() if item.ended_on)
    reply = send(admin, f"/api/periods/{old.id}/students/import", workbook(student(1)))
    refused(reply, 409, "Đợt khóa luận đã kết thúc nên không sửa được.")


def test_uploaded_list_is_not_kept(admin, session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "storage_dir", tmp_path)
    send(admin, SV, workbook(student(1)))
    assert UserDB(session).read_by_email("moi1@fit.test") is not None
    assert list(tmp_path.iterdir()) == []
