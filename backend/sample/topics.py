FREE = {
    "gv01": (
        "Phát hiện bình luận độc hại trên mạng xã hội tiếng Việt",
        "Xây dựng bộ dữ liệu bình luận có gán nhãn, so sánh ba mô hình phân loại và viết "
        "phần mở rộng cảnh báo trên trình duyệt.",
    ),
    "gv02": (
        "Xây dựng ứng dụng quản lý phòng máy thực hành",
        "Quản lý lịch dùng phòng máy, tình trạng thiết bị và phiếu báo hỏng của khoa.",
    ),
    "gv03": (
        "Thiết kế trò chơi học lập trình cho học sinh trung học cơ sở",
        "Trò chơi giải đố theo khối lệnh, bám sát chương trình Tin học lớp 8 và lớp 9.",
    ),
    "gv04": (
        "Ứng dụng thực tế ảo trong dạy học Tin học lớp 10",
        "Xây dựng ba bài thực hành tháo lắp máy tính trong môi trường thực tế ảo.",
    ),
}
WAITING = {
    "gv05": (
        "Nhận dạng chữ viết tay tiếng Việt bằng mạng nơ-ron tích chập",
        "Nhận dạng chữ viết tay có dấu trên phiếu nhập điểm và đánh giá độ chính xác.",
    ),
    "gv06": (
        "Giám sát lưu lượng mạng nội bộ bằng phần mềm nguồn mở",
        "Triển khai hệ thống thu thập, hiển thị và cảnh báo lưu lượng bất thường.",
    ),
}
REJECTED = (
    "Trí tuệ nhân tạo trong giáo dục",
    "Tìm hiểu các ứng dụng của trí tuệ nhân tạo trong giáo dục.",
    "Tên đề tài còn rộng. Thầy cô giới hạn lại một bài toán cụ thể rồi gửi lại.",
)
PROPOSED = (
    "Xây dựng ứng dụng tìm phòng trọ gần trường cho sinh viên",
    "Đề tài do sinh viên đề xuất. Ứng dụng cho phép đăng tin, lọc theo giá và khoảng cách.",
)
CHOSEN = {
    4: ("gv01", "Xây dựng hệ thống gợi ý tài liệu học tập cho sinh viên"),
    5: ("gv01", "Dự báo kết quả học tập từ dữ liệu học vụ"),
    6: ("gv02", "Xây dựng hệ thống đăng ký sử dụng thiết bị phòng học"),
    7: ("gv02", "Quản lý câu lạc bộ sinh viên trên nền tảng web"),
    8: ("gv01", "Chatbot tư vấn tuyển sinh dùng mô hình ngôn ngữ"),
    9: ("gv02", "Hệ thống chấm bài lập trình tự động"),
    10: ("gv01", "Nhận dạng khuôn mặt để điểm danh lớp học"),
    11: ("gv02", "Xây dựng cổng thông tin việc làm cho sinh viên"),
    12: ("gv01", "Phân loại tài liệu tiếng Việt theo chủ đề"),
    13: ("gv02", "Xây dựng ứng dụng đặt lịch tư vấn học tập"),
    14: ("gv04", "Thiết kế học liệu số tương tác cho môn Tin học lớp 6"),
    15: ("gv01", "Tóm tắt văn bản tiếng Việt cho báo chí điện tử"),
    16: ("gv04", "Xây dựng khóa học trực tuyến về kỹ năng số"),
    17: ("gv01", "Phát hiện gian lận trong thi trực tuyến"),
    18: ("gv02", "Hệ thống theo dõi năng lượng của tòa nhà"),
    21: ("gv03", "Thiết kế hệ thống bài tập lập trình tự chấm cho học sinh lớp 10"),
    22: ("gv02", "Xây dựng ứng dụng đặt chỗ phòng tự học"),
    23: ("gv06", "Xây dựng công cụ giám sát phòng máy từ xa"),
    24: ("gv06", "Phát hiện truy cập bất thường trên máy chủ web"),
    25: ("gv03", "Thiết kế trò chơi ôn tập Tin học lớp 7"),
    26: ("gv06", "Mô phỏng mạng máy tính phục vụ giảng dạy"),
    27: ("gv03", "Xây dựng ngân hàng câu hỏi Tin học lớp 11"),
    28: ("gv06", "Xây dựng hệ thống cảnh báo sự cố mạng cho toàn trường"),
    29: ("gv04", "Thiết kế bài giảng tương tác cho môn Tin học lớp 8"),
    30: ("gv04", "Xây dựng ứng dụng học tiếng Anh chuyên ngành"),
}
OLD = {
    1: ("gv01", "Tìm kiếm ngữ nghĩa trên kho tài liệu của khoa"),
    2: ("gv01", "Nhận dạng cảm xúc trong lời nói tiếng Việt"),
    3: ("gv01", "Gợi ý lộ trình học tập theo năng lực"),
    4: ("gv01", "Phát hiện tin giả trên báo điện tử"),
    5: ("gv01", "Nhận dạng biển số xe trong bãi gửi xe"),
    6: ("gv01", "Phân cụm câu hỏi thường gặp của sinh viên"),
    7: ("gv02", "Xây dựng hệ thống quản lý thực tập"),
    8: ("gv03", "Thiết kế bài giảng Tin học theo dự án"),
    9: ("gv01", "Dịch máy tiếng Việt và tiếng Khmer"),
    10: ("gv02", "Xây dựng ứng dụng quản lý thư viện khoa"),
}


def describe(title: str) -> str:
    return (
        f"{title}. Khóa luận gồm khảo sát hiện trạng, phân tích và thiết kế, cài đặt, "
        "đánh giá kết quả với người dùng thật."
    )
