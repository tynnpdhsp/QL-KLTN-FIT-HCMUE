from dataclasses import dataclass, field


@dataclass(frozen=True)
class Report:
    days_ago: int
    done: int
    work: str
    problems: str = ""
    comments: dict[str, str] = field(default_factory=dict)
    files: tuple[tuple[str, str], ...] = ()


REPORTS = {
    8: (
        Report(
            5,
            0,
            "Đọc 6 bài báo về chatbot tư vấn và ghi lại cách từng nhóm đánh giá câu trả lời.",
            "Em chưa chọn được mô hình ngôn ngữ chạy được trên máy của khoa.",
        ),
    ),
    10: (
        Report(
            4,
            1,
            "Khảo sát cách điểm danh ở ba lớp học phần, thu 420 ảnh khuôn mặt của 30 sinh viên.",
            comments={"gv01": "Em xin phép sinh viên trước khi dùng ảnh, ghi rõ trong khóa luận."},
        ),
    ),
    12: (
        Report(
            23,
            1,
            "Thu thập 12.000 bài báo thuộc 8 chủ đề, làm sạch và tách từ tiếng Việt.",
            comments={"gv01": "Số bài giữa các chủ đề còn lệch nhiều. Em cân bằng lại."},
        ),
        Report(
            14,
            2,
            "Cân bằng dữ liệu còn 9.600 bài. Thiết kế ba thử nghiệm và cách đo kết quả.",
            "Máy của em huấn luyện chậm, mỗi lần chạy mất khoảng 6 giờ.",
            {"gv01": "Em đăng ký dùng máy ở phòng A203, thầy đã báo với quản lý phòng."},
        ),
        Report(
            3,
            3,
            "Cài đặt xong ba mô hình phân loại. Mô hình tốt nhất đạt F1 là 0,91.\n"
            "Viết xong nháp chương 2.",
            "Hai chủ đề Kinh tế và Xã hội còn bị nhầm với nhau.",
            files=(
                ("Nháp chương 2.docx", "khoa_luan.docx"),
                ("Nháp chương 2.pdf", "khoa_luan.pdf"),
            ),
        ),
    ),
    13: (Report(16, 4, "Hoàn thành ứng dụng, thử với 12 sinh viên và ghi lại các lỗi gặp phải."),),
    14: (
        Report(20, 3, "Làm xong 6 bài học tương tác đầu tiên."),
        Report(
            15,
            5,
            "Hoàn thành 12 bài học, dạy thử hai tiết và viết xong khóa luận.",
            comments={"gv04": "Em kiểm tra lại phần trích dẫn trước khi nộp."},
        ),
    ),
    15: (
        Report(
            15,
            5,
            "Viết xong khóa luận, sửa theo góp ý ở lần báo cáo trực tiếp.",
            comments={"gv01": "Em nộp được rồi. Chuẩn bị bản trình bày 15 phút."},
        ),
    ),
    16: (Report(14, 5, "Hoàn thành khóa học 8 bài và viết xong phần đánh giá."),),
    17: (
        Report(
            18,
            5,
            "Hoàn thành khóa luận và chuẩn bị bản trình bày.",
            comments={
                "gv01": "Phần đánh giá đã rõ. Em rút gọn phần giới thiệu khi trình bày.",
                "gv05": "Em chuẩn bị sẵn đoạn phim chạy thử, phòng khi mất mạng.",
            },
        ),
    ),
    18: (
        Report(
            12,
            2,
            "Lắp xong 4 cảm biến ở tầng 2 và lưu được số liệu mỗi phút.",
            "Hai cảm biến còn lại giao trễ hai tuần.",
        ),
    ),
    28: (
        Report(9, 2, "Phân tích yêu cầu với người quản lý mạng của khoa, vẽ xong thiết kế."),
        Report(
            2,
            2,
            "Viết phần thu thập nhật ký của 5 thiết bị mạng.",
            "Phạm vi toàn trường quá rộng nên em xin đổi tên đề tài.",
            files=(("Phạm vi mới.docx", "de_cuong.docx"),),
        ),
    ),
    29: (
        Report(
            8,
            4,
            "Dạy thử 8 bài ở hai lớp 8, thu phiếu góp ý của 74 học sinh.",
            "Kết quả quét khóa luận chưa đạt, em phải viết lại chương 1.",
            {"gv04": "Em làm đơn gia hạn sớm để còn thời gian sửa."},
        ),
    ),
    30: (
        Report(
            1,
            3,
            "Làm xong phần học thẻ từ và phần kiểm tra, có 600 thuật ngữ.\n"
            "Bản chạy thử ở https://example.com/hoc-thuat-ngu.",
        ),
    ),
}

CHANGES = {
    28: "Xây dựng hệ thống cảnh báo sự cố mạng cho khoa Công nghệ Thông tin",
    30: "Xây dựng ứng dụng học thuật ngữ Tin học bằng tiếng Anh cho sinh viên",
}
REASONS = {
    18: "Thiết bị đo giao trễ nên em chưa đủ số liệu để đánh giá kết quả.",
    29: "Kết quả quét khóa luận chưa đạt. Em cần thêm thời gian viết lại chương 1 và "
    "trích dẫn lại các nguồn đã dùng.",
    30: "Em muốn thêm phần luyện phát âm vào ứng dụng.",
}
OLD_REASON = "Em chưa kịp thử nghiệm với người dùng nên xin nộp khóa luận ở đợt báo cáo 2."
REFUSAL = "Phần luyện phát âm nằm ngoài đề cương. Em hoàn thành phần đã đăng ký và nộp ở đợt này."
