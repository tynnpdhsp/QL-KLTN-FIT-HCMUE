from enum import StrEnum


class RoleName(StrEnum):
    ADMIN = "Quản trị"
    STUDENT = "SV"
    LECTURER = "GV"
    DEPARTMENT = "Bộ môn"
    DEAN = "BCN Khoa"
    SECRETARY = "Thư ký khoa"
    SUPPORT = "Hỗ trợ kỹ thuật"


class UserStatus(StrEnum):
    ACTIVE = "Hoạt động"
    LOCKED = "Đã khóa"


class Degree(StrEnum):
    MASTER = "Thạc sĩ"
    DOCTOR = "Tiến sĩ"


class Title(StrEnum):
    ASSOCIATE = "Phó giáo sư"
    PROFESSOR = "Giáo sư"


class TopicStatus(StrEnum):
    WAITING = "Chờ duyệt"
    APPROVED = "Đã duyệt"
    REJECTED = "Không duyệt"
    WITHDRAWN = "Đã gỡ"


class Level(StrEnum):
    MAIN_SUPERVISOR = "GVHD chính"
    SECOND_SUPERVISOR = "GVHD phụ"
    DEPARTMENT = "Bộ môn"
    DEAN = "BCN Khoa"
    COUNCIL_CHAIR = "Chủ tịch hội đồng"
    BALLOT_HEAD = "Trưởng ban kiểm phiếu"


class FormStatus(StrEnum):
    DRAFT = "Nháp"
    REJECTED = "Không đồng ý"
    DONE = "Hoàn thành"


WAITING_PREFIX = "Chờ "


def waiting(level: Level) -> str:
    return f"{WAITING_PREFIX}{level}"


class ApprovalResult(StrEnum):
    AGREED = "Đồng ý"
    REJECTED = "Không đồng ý"


class EmailStatus(StrEnum):
    WAITING = "Chờ gửi"
    SENT = "Đã gửi"
    FAILED = "Gửi lỗi"


class SupervisorRole(StrEnum):
    MAIN = "GVHD chính"
    SECOND = "GVHD phụ"


class Duty(StrEnum):
    CHAIR = "Chủ tịch"
    SECRETARY = "Thư ký"
    MEMBER = "Ủy viên"
    REVIEWER = "Ủy viên phản biện"


class BallotDuty(StrEnum):
    HEAD = "Trưởng ban"
    SECRETARY = "Thư ký"


class ScanStatus(StrEnum):
    PASSED = "Đạt"
    FAILED = "Chưa đạt"


NOT_SCANNED = "Chưa quét"


class DeadlineName(StrEnum):
    REGISTRATION = "Đăng ký đề tài"
    OUTLINE = "Nộp đề cương"
    REVISED_OUTLINE = "Nộp đề cương đã chỉnh sửa"
    THESIS = "Nộp khóa luận"
    EXTENSION = "Nộp đơn gia hạn"
    FINAL = "Nộp bản hoàn chỉnh"


class Conclusion(StrEnum):
    PASSED = "Thông qua đề cương"
    PASSED_WITH_CHANGES = "Thông qua đề cương nhưng sinh viên phải chỉnh sửa theo góp ý"
    FAILED = "Không thông qua đề cương"


class OutlineStage(StrEnum):
    UNASSIGNED = "Chưa có hội đồng"
    UNSCHEDULED = "Chờ lịch họp"
    WAITING = "Chờ hội đồng"
    PASSED = "Thông qua"
    PASSED_WITH_CHANGES = "Phải chỉnh sửa"
    FAILED = "Không thông qua"
