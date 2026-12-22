-- Mô hình dữ liệu quan hệ của Hệ thống quản lý khóa luận tốt nghiệp tại FIT-HCMUE (tiểu luận, mục 3.2.1).
-- Sinh tự động từ Cong_cu/du_lieu_mo_hinh_quan_he.py, không sửa tay. Hệ quản trị: PostgreSQL 16.

CREATE TABLE "Người dùng" (
    "mã người dùng" integer GENERATED ALWAYS AS IDENTITY,
    "họ tên" varchar(100) NOT NULL,
    "email" varchar(255) NOT NULL,
    "điện thoại" varchar(20),
    "địa chỉ liên lạc" varchar(255),
    "mật khẩu đã băm" varchar(255) NOT NULL,
    "trạng thái" varchar(30) NOT NULL,
    PRIMARY KEY ("mã người dùng")
);

CREATE TABLE "Vai trò" (
    "mã vai trò" integer GENERATED ALWAYS AS IDENTITY,
    "tên vai trò" varchar(50) NOT NULL,
    PRIMARY KEY ("mã vai trò")
);

CREATE TABLE "SV" (
    "mã người dùng" integer,
    "mã số" varchar(20) NOT NULL,
    "ngày sinh" date,
    "nơi sinh" varchar(100),
    "khóa" varchar(10) NOT NULL,
    "lớp" varchar(20) NOT NULL,
    "hệ đào tạo" varchar(50) NOT NULL,
    "mã ngành" integer NOT NULL,
    PRIMARY KEY ("mã người dùng")
);

CREATE TABLE "GV" (
    "mã người dùng" integer,
    "học hàm" varchar(30),
    "học vị" varchar(30),
    "đơn vị công tác" varchar(255),
    "mã bộ môn" integer,
    PRIMARY KEY ("mã người dùng")
);

CREATE TABLE "Ngành" (
    "mã ngành" integer GENERATED ALWAYS AS IDENTITY,
    "tên ngành" varchar(100) NOT NULL,
    PRIMARY KEY ("mã ngành")
);

CREATE TABLE "Bộ môn" (
    "mã bộ môn" integer GENERATED ALWAYS AS IDENTITY,
    "tên bộ môn" varchar(150) NOT NULL,
    PRIMARY KEY ("mã bộ môn")
);

CREATE TABLE "Email" (
    "mã email" integer GENERATED ALWAYS AS IDENTITY,
    "tiêu đề" varchar(255) NOT NULL,
    "nội dung" text NOT NULL,
    "thời điểm gửi" timestamp NOT NULL,
    "trạng thái gửi" varchar(20) NOT NULL,
    "mã người nhận" integer NOT NULL,
    PRIMARY KEY ("mã email")
);

CREATE TABLE "Nhật ký hoạt động" (
    "mã nhật ký" integer GENERATED ALWAYS AS IDENTITY,
    "thời điểm" timestamp NOT NULL,
    "loại thao tác" varchar(50) NOT NULL,
    "nội dung" text NOT NULL,
    "mã người thực hiện" integer NOT NULL,
    PRIMARY KEY ("mã nhật ký")
);

CREATE TABLE "Hướng dẫn sử dụng" (
    "mã hướng dẫn" integer GENERATED ALWAYS AS IDENTITY,
    "chức năng" varchar(150) NOT NULL,
    "nội dung" text NOT NULL,
    "mã vai trò" integer NOT NULL,
    PRIMARY KEY ("mã hướng dẫn")
);

CREATE TABLE "Thông tin cập nhật" (
    "mã thông tin cập nhật" integer GENERATED ALWAYS AS IDENTITY,
    "ngày cập nhật" date NOT NULL,
    "nội dung thay đổi" text NOT NULL,
    PRIMARY KEY ("mã thông tin cập nhật")
);

CREATE TABLE "Góp ý" (
    "mã góp ý" integer GENERATED ALWAYS AS IDENTITY,
    "loại" varchar(50) NOT NULL,
    "nội dung" text NOT NULL,
    "thời điểm gửi" timestamp NOT NULL,
    "mã người gửi" integer NOT NULL,
    PRIMARY KEY ("mã góp ý")
);

CREATE TABLE "Phản hồi" (
    "mã phản hồi" integer GENERATED ALWAYS AS IDENTITY,
    "nội dung" text NOT NULL,
    "thời điểm" timestamp NOT NULL,
    "mã góp ý" integer NOT NULL,
    PRIMARY KEY ("mã phản hồi")
);

CREATE TABLE "Vai trò của người dùng" (
    "mã người dùng" integer,
    "mã vai trò" integer,
    PRIMARY KEY ("mã người dùng", "mã vai trò")
);

CREATE TABLE "Thông tin cập nhật đã xem" (
    "mã người dùng" integer,
    "mã thông tin cập nhật" integer,
    PRIMARY KEY ("mã người dùng", "mã thông tin cập nhật")
);

CREATE TABLE "Đợt khóa luận" (
    "mã đợt khóa luận" integer GENERATED ALWAYS AS IDENTITY,
    "năm học" varchar(20) NOT NULL,
    "số tháng gia hạn" smallint,
    "ngày kết thúc gia hạn" date,
    "số ngày nhắc trước hạn" smallint,
    "dung lượng tệp tối đa" integer,
    "ngày kết thúc" date,
    PRIMARY KEY ("mã đợt khóa luận")
);

CREATE TABLE "Đợt báo cáo" (
    "mã đợt báo cáo" integer GENERATED ALWAYS AS IDENTITY,
    "số thứ tự" smallint NOT NULL,
    "mã đợt khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã đợt báo cáo")
);

CREATE TABLE "Lần nộp" (
    "mã lần nộp" integer GENERATED ALWAYS AS IDENTITY,
    "tên lần nộp" varchar(100) NOT NULL,
    "hạn nộp" timestamp,
    "tính bắt buộc" boolean NOT NULL,
    "mã đợt khóa luận" integer NOT NULL,
    "mã đợt báo cáo" integer,
    PRIMARY KEY ("mã lần nộp")
);

CREATE TABLE "SV của đợt" (
    "mã SV của đợt" integer GENERATED ALWAYS AS IDENTITY,
    "mã SV" integer NOT NULL,
    "mã đợt khóa luận" integer NOT NULL,
    "mã đợt báo cáo" integer,
    PRIMARY KEY ("mã SV của đợt"),
    UNIQUE ("mã SV", "mã đợt khóa luận")
);

CREATE TABLE "Thông báo" (
    "mã thông báo" integer GENERATED ALWAYS AS IDENTITY,
    "tiêu đề" varchar(255) NOT NULL,
    "nội dung" text NOT NULL,
    "ngày đăng" date NOT NULL,
    "mã đợt khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã thông báo")
);

CREATE TABLE "Biểu mẫu" (
    "mã biểu mẫu" integer GENERATED ALWAYS AS IDENTITY,
    "tên biểu mẫu" varchar(255) NOT NULL,
    "tệp" varchar(500) NOT NULL,
    PRIMARY KEY ("mã biểu mẫu")
);

CREATE TABLE "Quyết định" (
    "mã quyết định" integer GENERATED ALWAYS AS IDENTITY,
    "loại quyết định" varchar(50) NOT NULL,
    "tệp quyết định" varchar(500) NOT NULL,
    "ngày tải lên" date NOT NULL,
    "mã đợt khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã quyết định")
);

CREATE TABLE "Tệp đã xuất" (
    "mã tệp đã xuất" integer GENERATED ALWAYS AS IDENTITY,
    "tên tệp" varchar(255) NOT NULL,
    "loại" varchar(50) NOT NULL,
    "thời điểm xuất" timestamp NOT NULL,
    "mã đợt khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã tệp đã xuất")
);

CREATE TABLE "Mức quy định" (
    "mã mức quy định" integer GENERATED ALWAYS AS IDENTITY,
    "số đề tài tối đa được thanh toán" smallint NOT NULL,
    "mức điểm đạt" numeric(3,1) NOT NULL,
    "ngày áp dụng" date NOT NULL,
    PRIMARY KEY ("mã mức quy định")
);

CREATE TABLE "Thống kê thù lao" (
    "mã thống kê thù lao" integer GENERATED ALWAYS AS IDENTITY,
    "số đề tài hướng dẫn" smallint NOT NULL,
    "số đề tài được thanh toán" smallint NOT NULL,
    "số lần làm Chủ tịch" smallint NOT NULL,
    "số lần làm Thư ký" smallint NOT NULL,
    "số lần làm Ủy viên phản biện" smallint NOT NULL,
    "mã đợt báo cáo" integer NOT NULL,
    "mã GV" integer NOT NULL,
    PRIMARY KEY ("mã thống kê thù lao"),
    UNIQUE ("mã đợt báo cáo", "mã GV")
);

CREATE TABLE "Số SV hướng dẫn tối đa" (
    "mã mức quy định" integer,
    "học vị hoặc học hàm" varchar(30),
    "số SV tối đa" smallint NOT NULL,
    PRIMARY KEY ("mã mức quy định", "học vị hoặc học hàm")
);

CREATE TABLE "Mẫu" (
    "mã mẫu" integer GENERATED ALWAYS AS IDENTITY,
    "ngày lập" date NOT NULL,
    "trạng thái" varchar(30) NOT NULL,
    "tệp lúc hoàn thành" varchar(500),
    "mã người lập" integer NOT NULL,
    PRIMARY KEY ("mã mẫu")
);

CREATE TABLE "Mẫu cần xác nhận" (
    "mã mẫu" integer,
    PRIMARY KEY ("mã mẫu")
);

CREATE TABLE "Xác nhận" (
    "mã xác nhận" integer GENERATED ALWAYS AS IDENTITY,
    "cấp" smallint NOT NULL,
    "kết quả" varchar(20) NOT NULL,
    "ý kiến" text,
    "thời điểm" timestamp NOT NULL,
    "mã mẫu" integer NOT NULL,
    "mã người xác nhận" integer NOT NULL,
    PRIMARY KEY ("mã xác nhận")
);

CREATE TABLE "Chữ ký" (
    "mã chữ ký" integer GENERATED ALWAYS AS IDENTITY,
    "ảnh chữ ký" varchar(500) NOT NULL,
    "thời điểm ký" timestamp NOT NULL,
    "mã mẫu" integer NOT NULL,
    "mã người ký" integer NOT NULL,
    PRIMARY KEY ("mã chữ ký")
);

CREATE TABLE "Đề tài" (
    "mã đề tài" integer GENERATED ALWAYS AS IDENTITY,
    "tên đề tài" varchar(500) NOT NULL,
    "mô tả" text NOT NULL,
    "trạng thái duyệt" varchar(30) NOT NULL,
    "ý kiến của Bộ môn" text,
    "mã đợt khóa luận" integer NOT NULL,
    "mã GV ra đề tài" integer NOT NULL,
    "mã bộ môn" integer NOT NULL,
    "mã SV đề xuất" integer,
    PRIMARY KEY ("mã đề tài")
);

CREATE TABLE "Phiếu đăng ký đề tài" (
    "mã mẫu" integer,
    "tệp bảng điểm" varchar(500),
    "xác nhận SV đủ năng lực" boolean,
    "mã SV của đợt" integer NOT NULL,
    "mã đề tài" integer NOT NULL,
    "mã GV được mời" integer,
    PRIMARY KEY ("mã mẫu"),
    UNIQUE ("mã SV của đợt")
);

CREATE TABLE "Người hướng dẫn" (
    "mã người hướng dẫn" integer GENERATED ALWAYS AS IDENTITY,
    "vai trò hướng dẫn" varchar(20) NOT NULL,
    "hưởng thù lao" boolean,
    "mã SV của đợt" integer NOT NULL,
    "mã GV" integer NOT NULL,
    PRIMARY KEY ("mã người hướng dẫn"),
    UNIQUE ("mã SV của đợt", "mã GV")
);

CREATE TABLE "Phiếu thay đổi đề tài" (
    "mã mẫu" integer,
    "tên đề tài mới" varchar(500),
    "mô tả đề tài mới" text,
    "mã SV của đợt" integer NOT NULL,
    "mã đề tài" integer NOT NULL,
    PRIMARY KEY ("mã mẫu")
);

CREATE TABLE "Đơn gia hạn" (
    "mã mẫu" integer,
    "lý do gia hạn" text,
    "số tháng gia hạn" smallint NOT NULL,
    "ngày kết thúc gia hạn" date NOT NULL,
    "mã SV của đợt" integer NOT NULL,
    PRIMARY KEY ("mã mẫu"),
    UNIQUE ("mã SV của đợt")
);

CREATE TABLE "Đề cương" (
    "mã mẫu" integer,
    "tệp .docx" varchar(500),
    "tệp .pdf" varchar(500),
    "tệp .docx đã chỉnh sửa" varchar(500),
    "tệp .pdf đã chỉnh sửa" varchar(500),
    "số tuần thực hiện" smallint,
    "mã SV của đợt" integer NOT NULL,
    "mã hội đồng" integer,
    PRIMARY KEY ("mã mẫu"),
    UNIQUE ("mã SV của đợt")
);

CREATE TABLE "Công việc dự kiến" (
    "mã công việc" integer GENERATED ALWAYS AS IDENTITY,
    "tuần" varchar(20) NOT NULL,
    "công việc" text NOT NULL,
    "ghi chú" text,
    "mã đề cương" integer NOT NULL,
    PRIMARY KEY ("mã công việc")
);

CREATE TABLE "Báo cáo tiến độ" (
    "mã báo cáo tiến độ" integer GENERATED ALWAYS AS IDENTITY,
    "ngày gửi" date NOT NULL,
    "nội dung đã làm" text NOT NULL,
    "vấn đề gặp phải" text,
    "phần trăm tiến độ" smallint,
    "góp ý của GVHD" text,
    "mã SV của đợt" integer NOT NULL,
    PRIMARY KEY ("mã báo cáo tiến độ")
);

CREATE TABLE "Công việc đã hoàn thành" (
    "mã báo cáo tiến độ" integer,
    "mã công việc" integer,
    PRIMARY KEY ("mã báo cáo tiến độ", "mã công việc")
);

CREATE TABLE "Hội đồng" (
    "mã hội đồng" integer GENERATED ALWAYS AS IDENTITY,
    "thời gian họp" timestamp,
    "địa điểm họp" varchar(255),
    "mã đợt khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã hội đồng")
);

CREATE TABLE "Hội đồng thông qua đề cương" (
    "mã hội đồng" integer,
    PRIMARY KEY ("mã hội đồng")
);

CREATE TABLE "Hội đồng chấm" (
    "mã hội đồng" integer,
    "mã khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã hội đồng"),
    UNIQUE ("mã khóa luận")
);

CREATE TABLE "Thành viên hội đồng" (
    "mã thành viên hội đồng" integer GENERATED ALWAYS AS IDENTITY,
    "nhiệm vụ" varchar(30) NOT NULL,
    "nhiệm vụ trong ban kiểm phiếu" varchar(30),
    "mã hội đồng" integer NOT NULL,
    "mã GV" integer NOT NULL,
    PRIMARY KEY ("mã thành viên hội đồng"),
    UNIQUE ("mã hội đồng", "mã GV")
);

CREATE TABLE "Phiếu nhận xét đề cương" (
    "mã mẫu" integer,
    "nhận xét về nội dung" text,
    "ý kiến khác" text,
    "kết luận về tên đề tài" text,
    "kết luận về nội dung" text,
    "mã đề cương" integer NOT NULL,
    PRIMARY KEY ("mã mẫu")
);

CREATE TABLE "Biên bản thông qua đề cương" (
    "mã mẫu" integer,
    "tiến trình họp" text,
    "kết luận về tên đề tài" text,
    "kết luận về nội dung" text,
    "kết luận" varchar(100),
    "cho nộp lại" boolean,
    "mã đề cương" integer NOT NULL,
    PRIMARY KEY ("mã mẫu")
);

CREATE TABLE "Khóa luận" (
    "mã khóa luận" integer GENERATED ALWAYS AS IDENTITY,
    "tệp .docx" varchar(500) NOT NULL,
    "tệp .pdf" varchar(500) NOT NULL,
    "ngày nộp" timestamp NOT NULL,
    "mã SV của đợt" integer NOT NULL,
    "mã đợt báo cáo" integer NOT NULL,
    PRIMARY KEY ("mã khóa luận")
);

CREATE TABLE "Kết quả quét" (
    "mã kết quả quét" integer GENERATED ALWAYS AS IDENTITY,
    "tệp kết quả" varchar(500) NOT NULL,
    "tỷ lệ trùng lặp" smallint NOT NULL,
    "kết quả" varchar(20) NOT NULL,
    "mã khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã kết quả quét"),
    UNIQUE ("mã khóa luận")
);

CREATE TABLE "Nhận xét của GVHD" (
    "mã mẫu" integer,
    "tinh thần thái độ" text,
    "đánh giá theo tiêu chí" text,
    "đánh giá chung" text,
    "kết luận" varchar(100),
    "mã khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã mẫu"),
    UNIQUE ("mã khóa luận")
);

CREATE TABLE "Đơn xin bảo vệ" (
    "mã mẫu" integer,
    "mã khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã mẫu"),
    UNIQUE ("mã khóa luận")
);

CREATE TABLE "Nhận xét của phản biện" (
    "mã mẫu" integer,
    "nhận xét về hình thức" text,
    "nhận xét về nội dung và kết quả" text,
    "nhận xét khác" text,
    "câu hỏi" text,
    "đề nghị cho bảo vệ" boolean,
    "mã hội đồng chấm" integer NOT NULL,
    PRIMARY KEY ("mã mẫu"),
    UNIQUE ("mã hội đồng chấm")
);

CREATE TABLE "Biên bản đánh giá" (
    "mã mẫu" integer,
    "số thành viên có mặt" smallint,
    "thành viên vắng" text,
    "diễn tiến buổi bảo vệ" text,
    "đóng góp của khóa luận" text,
    "ý kiến khác" text,
    "mã hội đồng chấm" integer NOT NULL,
    "mã thành viên được ủy quyền" integer NOT NULL,
    PRIMARY KEY ("mã mẫu"),
    UNIQUE ("mã hội đồng chấm"),
    UNIQUE ("mã thành viên được ủy quyền")
);

CREATE TABLE "Biên bản kiểm phiếu" (
    "mã mẫu" integer,
    "số phiếu đã phát" smallint,
    "số phiếu không dùng" smallint,
    "số phiếu hợp lệ" smallint,
    "số phiếu không hợp lệ" smallint,
    "điểm trung bình" numeric(3,1),
    "mã hội đồng chấm" integer NOT NULL,
    PRIMARY KEY ("mã mẫu"),
    UNIQUE ("mã hội đồng chấm")
);

CREATE TABLE "Phiếu chấm" (
    "mã phiếu chấm" integer GENERATED ALWAYS AS IDENTITY,
    "điểm" numeric(3,1),
    "tính hợp lệ" boolean NOT NULL,
    "mã biên bản kiểm phiếu" integer NOT NULL,
    "mã thành viên hội đồng" integer NOT NULL,
    PRIMARY KEY ("mã phiếu chấm"),
    UNIQUE ("mã thành viên hội đồng")
);

CREATE TABLE "Bản xác nhận chỉnh sửa" (
    "mã mẫu" integer,
    "các ý chính đã sửa" text,
    "mã khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã mẫu"),
    UNIQUE ("mã khóa luận")
);

CREATE TABLE "Bản hoàn chỉnh" (
    "mã bản hoàn chỉnh" integer GENERATED ALWAYS AS IDENTITY,
    "tệp .docx" varchar(500) NOT NULL,
    "tệp .pdf" varchar(500) NOT NULL,
    "tệp mã nguồn" varchar(500),
    "đường dẫn mã nguồn" varchar(500),
    "ngày nộp" timestamp NOT NULL,
    "mã khóa luận" integer NOT NULL,
    PRIMARY KEY ("mã bản hoàn chỉnh"),
    UNIQUE ("mã khóa luận")
);

CREATE TABLE "Bản lưu SV" (
    "mã đợt khóa luận" integer,
    "mã SV" integer,
    "họ tên" varchar(100) NOT NULL,
    "email" varchar(255) NOT NULL,
    "điện thoại" varchar(20),
    "địa chỉ liên lạc" varchar(255),
    "mã số" varchar(20) NOT NULL,
    "ngày sinh" date,
    "nơi sinh" varchar(100),
    "khóa" varchar(10) NOT NULL,
    "lớp" varchar(20) NOT NULL,
    "hệ đào tạo" varchar(50) NOT NULL,
    "mã ngành" integer NOT NULL,
    PRIMARY KEY ("mã đợt khóa luận", "mã SV")
);

CREATE TABLE "Bản lưu GV" (
    "mã đợt khóa luận" integer,
    "mã GV" integer,
    "họ tên" varchar(100) NOT NULL,
    "email" varchar(255) NOT NULL,
    "điện thoại" varchar(20),
    "địa chỉ liên lạc" varchar(255),
    "học hàm" varchar(30),
    "học vị" varchar(30),
    "đơn vị công tác" varchar(255),
    "mã bộ môn" integer,
    PRIMARY KEY ("mã đợt khóa luận", "mã GV")
);

CREATE TABLE "Bản lưu ngành" (
    "mã đợt khóa luận" integer,
    "mã ngành" integer,
    "tên ngành" varchar(100) NOT NULL,
    PRIMARY KEY ("mã đợt khóa luận", "mã ngành")
);

CREATE TABLE "Bản lưu bộ môn" (
    "mã đợt khóa luận" integer,
    "mã bộ môn" integer,
    "tên bộ môn" varchar(150) NOT NULL,
    PRIMARY KEY ("mã đợt khóa luận", "mã bộ môn")
);

ALTER TABLE "SV" ADD FOREIGN KEY ("mã người dùng") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "SV" ADD FOREIGN KEY ("mã ngành") REFERENCES "Ngành" ("mã ngành");
ALTER TABLE "GV" ADD FOREIGN KEY ("mã người dùng") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "GV" ADD FOREIGN KEY ("mã bộ môn") REFERENCES "Bộ môn" ("mã bộ môn");
ALTER TABLE "Email" ADD FOREIGN KEY ("mã người nhận") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "Nhật ký hoạt động" ADD FOREIGN KEY ("mã người thực hiện") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "Hướng dẫn sử dụng" ADD FOREIGN KEY ("mã vai trò") REFERENCES "Vai trò" ("mã vai trò");
ALTER TABLE "Góp ý" ADD FOREIGN KEY ("mã người gửi") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "Phản hồi" ADD FOREIGN KEY ("mã góp ý") REFERENCES "Góp ý" ("mã góp ý");
ALTER TABLE "Vai trò của người dùng" ADD FOREIGN KEY ("mã người dùng") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "Vai trò của người dùng" ADD FOREIGN KEY ("mã vai trò") REFERENCES "Vai trò" ("mã vai trò");
ALTER TABLE "Thông tin cập nhật đã xem" ADD FOREIGN KEY ("mã người dùng") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "Thông tin cập nhật đã xem" ADD FOREIGN KEY ("mã thông tin cập nhật") REFERENCES "Thông tin cập nhật" ("mã thông tin cập nhật");
ALTER TABLE "Đợt báo cáo" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Lần nộp" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Lần nộp" ADD FOREIGN KEY ("mã đợt báo cáo") REFERENCES "Đợt báo cáo" ("mã đợt báo cáo");
ALTER TABLE "SV của đợt" ADD FOREIGN KEY ("mã SV") REFERENCES "SV" ("mã người dùng");
ALTER TABLE "SV của đợt" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "SV của đợt" ADD FOREIGN KEY ("mã đợt báo cáo") REFERENCES "Đợt báo cáo" ("mã đợt báo cáo");
ALTER TABLE "Thông báo" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Quyết định" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Tệp đã xuất" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Thống kê thù lao" ADD FOREIGN KEY ("mã đợt báo cáo") REFERENCES "Đợt báo cáo" ("mã đợt báo cáo");
ALTER TABLE "Thống kê thù lao" ADD FOREIGN KEY ("mã GV") REFERENCES "GV" ("mã người dùng");
ALTER TABLE "Số SV hướng dẫn tối đa" ADD FOREIGN KEY ("mã mức quy định") REFERENCES "Mức quy định" ("mã mức quy định");
ALTER TABLE "Mẫu" ADD FOREIGN KEY ("mã người lập") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "Mẫu cần xác nhận" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu" ("mã mẫu");
ALTER TABLE "Xác nhận" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Xác nhận" ADD FOREIGN KEY ("mã người xác nhận") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "Chữ ký" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu" ("mã mẫu");
ALTER TABLE "Chữ ký" ADD FOREIGN KEY ("mã người ký") REFERENCES "Người dùng" ("mã người dùng");
ALTER TABLE "Đề tài" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Đề tài" ADD FOREIGN KEY ("mã GV ra đề tài") REFERENCES "GV" ("mã người dùng");
ALTER TABLE "Đề tài" ADD FOREIGN KEY ("mã bộ môn") REFERENCES "Bộ môn" ("mã bộ môn");
ALTER TABLE "Đề tài" ADD FOREIGN KEY ("mã SV đề xuất") REFERENCES "SV" ("mã người dùng");
ALTER TABLE "Phiếu đăng ký đề tài" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Phiếu đăng ký đề tài" ADD FOREIGN KEY ("mã SV của đợt") REFERENCES "SV của đợt" ("mã SV của đợt");
ALTER TABLE "Phiếu đăng ký đề tài" ADD FOREIGN KEY ("mã đề tài") REFERENCES "Đề tài" ("mã đề tài");
ALTER TABLE "Phiếu đăng ký đề tài" ADD FOREIGN KEY ("mã GV được mời") REFERENCES "GV" ("mã người dùng");
ALTER TABLE "Người hướng dẫn" ADD FOREIGN KEY ("mã SV của đợt") REFERENCES "SV của đợt" ("mã SV của đợt");
ALTER TABLE "Người hướng dẫn" ADD FOREIGN KEY ("mã GV") REFERENCES "GV" ("mã người dùng");
ALTER TABLE "Phiếu thay đổi đề tài" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Phiếu thay đổi đề tài" ADD FOREIGN KEY ("mã SV của đợt") REFERENCES "SV của đợt" ("mã SV của đợt");
ALTER TABLE "Phiếu thay đổi đề tài" ADD FOREIGN KEY ("mã đề tài") REFERENCES "Đề tài" ("mã đề tài");
ALTER TABLE "Đơn gia hạn" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Đơn gia hạn" ADD FOREIGN KEY ("mã SV của đợt") REFERENCES "SV của đợt" ("mã SV của đợt");
ALTER TABLE "Đề cương" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Đề cương" ADD FOREIGN KEY ("mã SV của đợt") REFERENCES "SV của đợt" ("mã SV của đợt");
ALTER TABLE "Đề cương" ADD FOREIGN KEY ("mã hội đồng") REFERENCES "Hội đồng thông qua đề cương" ("mã hội đồng");
ALTER TABLE "Công việc dự kiến" ADD FOREIGN KEY ("mã đề cương") REFERENCES "Đề cương" ("mã mẫu");
ALTER TABLE "Báo cáo tiến độ" ADD FOREIGN KEY ("mã SV của đợt") REFERENCES "SV của đợt" ("mã SV của đợt");
ALTER TABLE "Công việc đã hoàn thành" ADD FOREIGN KEY ("mã báo cáo tiến độ") REFERENCES "Báo cáo tiến độ" ("mã báo cáo tiến độ");
ALTER TABLE "Công việc đã hoàn thành" ADD FOREIGN KEY ("mã công việc") REFERENCES "Công việc dự kiến" ("mã công việc");
ALTER TABLE "Hội đồng" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Hội đồng thông qua đề cương" ADD FOREIGN KEY ("mã hội đồng") REFERENCES "Hội đồng" ("mã hội đồng");
ALTER TABLE "Hội đồng chấm" ADD FOREIGN KEY ("mã hội đồng") REFERENCES "Hội đồng" ("mã hội đồng");
ALTER TABLE "Hội đồng chấm" ADD FOREIGN KEY ("mã khóa luận") REFERENCES "Khóa luận" ("mã khóa luận");
ALTER TABLE "Thành viên hội đồng" ADD FOREIGN KEY ("mã hội đồng") REFERENCES "Hội đồng" ("mã hội đồng");
ALTER TABLE "Thành viên hội đồng" ADD FOREIGN KEY ("mã GV") REFERENCES "GV" ("mã người dùng");
ALTER TABLE "Phiếu nhận xét đề cương" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu" ("mã mẫu");
ALTER TABLE "Phiếu nhận xét đề cương" ADD FOREIGN KEY ("mã đề cương") REFERENCES "Đề cương" ("mã mẫu");
ALTER TABLE "Biên bản thông qua đề cương" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Biên bản thông qua đề cương" ADD FOREIGN KEY ("mã đề cương") REFERENCES "Đề cương" ("mã mẫu");
ALTER TABLE "Khóa luận" ADD FOREIGN KEY ("mã SV của đợt") REFERENCES "SV của đợt" ("mã SV của đợt");
ALTER TABLE "Khóa luận" ADD FOREIGN KEY ("mã đợt báo cáo") REFERENCES "Đợt báo cáo" ("mã đợt báo cáo");
ALTER TABLE "Kết quả quét" ADD FOREIGN KEY ("mã khóa luận") REFERENCES "Khóa luận" ("mã khóa luận");
ALTER TABLE "Nhận xét của GVHD" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu" ("mã mẫu");
ALTER TABLE "Nhận xét của GVHD" ADD FOREIGN KEY ("mã khóa luận") REFERENCES "Khóa luận" ("mã khóa luận");
ALTER TABLE "Đơn xin bảo vệ" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Đơn xin bảo vệ" ADD FOREIGN KEY ("mã khóa luận") REFERENCES "Khóa luận" ("mã khóa luận");
ALTER TABLE "Nhận xét của phản biện" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu" ("mã mẫu");
ALTER TABLE "Nhận xét của phản biện" ADD FOREIGN KEY ("mã hội đồng chấm") REFERENCES "Hội đồng chấm" ("mã hội đồng");
ALTER TABLE "Biên bản đánh giá" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Biên bản đánh giá" ADD FOREIGN KEY ("mã hội đồng chấm") REFERENCES "Hội đồng chấm" ("mã hội đồng");
ALTER TABLE "Biên bản đánh giá" ADD FOREIGN KEY ("mã thành viên được ủy quyền") REFERENCES "Thành viên hội đồng" ("mã thành viên hội đồng");
ALTER TABLE "Biên bản kiểm phiếu" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Biên bản kiểm phiếu" ADD FOREIGN KEY ("mã hội đồng chấm") REFERENCES "Hội đồng chấm" ("mã hội đồng");
ALTER TABLE "Phiếu chấm" ADD FOREIGN KEY ("mã biên bản kiểm phiếu") REFERENCES "Biên bản kiểm phiếu" ("mã mẫu");
ALTER TABLE "Phiếu chấm" ADD FOREIGN KEY ("mã thành viên hội đồng") REFERENCES "Thành viên hội đồng" ("mã thành viên hội đồng");
ALTER TABLE "Bản xác nhận chỉnh sửa" ADD FOREIGN KEY ("mã mẫu") REFERENCES "Mẫu cần xác nhận" ("mã mẫu");
ALTER TABLE "Bản xác nhận chỉnh sửa" ADD FOREIGN KEY ("mã khóa luận") REFERENCES "Khóa luận" ("mã khóa luận");
ALTER TABLE "Bản hoàn chỉnh" ADD FOREIGN KEY ("mã khóa luận") REFERENCES "Khóa luận" ("mã khóa luận");
ALTER TABLE "Bản lưu SV" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Bản lưu SV" ADD FOREIGN KEY ("mã đợt khóa luận", "mã ngành") REFERENCES "Bản lưu ngành" ("mã đợt khóa luận", "mã ngành");
ALTER TABLE "Bản lưu SV" ADD FOREIGN KEY ("mã SV") REFERENCES "SV" ("mã người dùng");
ALTER TABLE "Bản lưu GV" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Bản lưu GV" ADD FOREIGN KEY ("mã đợt khóa luận", "mã bộ môn") REFERENCES "Bản lưu bộ môn" ("mã đợt khóa luận", "mã bộ môn");
ALTER TABLE "Bản lưu GV" ADD FOREIGN KEY ("mã GV") REFERENCES "GV" ("mã người dùng");
ALTER TABLE "Bản lưu ngành" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Bản lưu ngành" ADD FOREIGN KEY ("mã ngành") REFERENCES "Ngành" ("mã ngành");
ALTER TABLE "Bản lưu bộ môn" ADD FOREIGN KEY ("mã đợt khóa luận") REFERENCES "Đợt khóa luận" ("mã đợt khóa luận");
ALTER TABLE "Bản lưu bộ môn" ADD FOREIGN KEY ("mã bộ môn") REFERENCES "Bộ môn" ("mã bộ môn");
