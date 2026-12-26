-- Tên tiếng Việt của bảng và cột, xem được trong pgAdmin hoặc bằng lệnh \d+ của psql.

COMMENT ON TABLE users IS 'Người dùng';
COMMENT ON COLUMN users.id IS 'Mã người dùng';
COMMENT ON COLUMN users.name IS 'Họ tên';
COMMENT ON COLUMN users.email IS 'Email';
COMMENT ON COLUMN users.phone IS 'Điện thoại';
COMMENT ON COLUMN users.address IS 'Địa chỉ liên lạc';
COMMENT ON COLUMN users.password_hash IS 'Mật khẩu đã băm';
COMMENT ON COLUMN users.status IS 'Trạng thái';

COMMENT ON TABLE roles IS 'Vai trò';
COMMENT ON COLUMN roles.id IS 'Mã vai trò';
COMMENT ON COLUMN roles.name IS 'Tên vai trò';

COMMENT ON TABLE students IS 'SV';
COMMENT ON COLUMN students.id IS 'Mã người dùng';
COMMENT ON COLUMN students.code IS 'Mã số';
COMMENT ON COLUMN students.birthday IS 'Ngày sinh';
COMMENT ON COLUMN students.birthplace IS 'Nơi sinh';
COMMENT ON COLUMN students.course IS 'Khóa';
COMMENT ON COLUMN students.class_name IS 'Lớp';
COMMENT ON COLUMN students.program IS 'Hệ đào tạo';
COMMENT ON COLUMN students.major_id IS 'Mã ngành';

COMMENT ON TABLE lecturers IS 'GV';
COMMENT ON COLUMN lecturers.id IS 'Mã người dùng';
COMMENT ON COLUMN lecturers.title IS 'Học hàm';
COMMENT ON COLUMN lecturers.degree IS 'Học vị';
COMMENT ON COLUMN lecturers.workplace IS 'Đơn vị công tác';
COMMENT ON COLUMN lecturers.department_id IS 'Mã bộ môn';

COMMENT ON TABLE majors IS 'Ngành';
COMMENT ON COLUMN majors.id IS 'Mã ngành';
COMMENT ON COLUMN majors.name IS 'Tên ngành';

COMMENT ON TABLE departments IS 'Bộ môn';
COMMENT ON COLUMN departments.id IS 'Mã bộ môn';
COMMENT ON COLUMN departments.name IS 'Tên bộ môn';

COMMENT ON TABLE emails IS 'Email';
COMMENT ON COLUMN emails.id IS 'Mã email';
COMMENT ON COLUMN emails.subject IS 'Tiêu đề';
COMMENT ON COLUMN emails.body IS 'Nội dung';
COMMENT ON COLUMN emails.sent_at IS 'Thời điểm gửi';
COMMENT ON COLUMN emails.status IS 'Trạng thái gửi';
COMMENT ON COLUMN emails.recipient_id IS 'Mã người nhận';

COMMENT ON TABLE activity_logs IS 'Nhật ký hoạt động';
COMMENT ON COLUMN activity_logs.id IS 'Mã nhật ký';
COMMENT ON COLUMN activity_logs.at IS 'Thời điểm';
COMMENT ON COLUMN activity_logs.action IS 'Loại thao tác';
COMMENT ON COLUMN activity_logs.content IS 'Nội dung';
COMMENT ON COLUMN activity_logs.user_id IS 'Mã người thực hiện';

COMMENT ON TABLE user_guides IS 'Hướng dẫn sử dụng';
COMMENT ON COLUMN user_guides.id IS 'Mã hướng dẫn';
COMMENT ON COLUMN user_guides.feature IS 'Chức năng';
COMMENT ON COLUMN user_guides.content IS 'Nội dung';
COMMENT ON COLUMN user_guides.role_id IS 'Mã vai trò';

COMMENT ON TABLE release_notes IS 'Thông tin cập nhật';
COMMENT ON COLUMN release_notes.id IS 'Mã thông tin cập nhật';
COMMENT ON COLUMN release_notes.released_on IS 'Ngày cập nhật';
COMMENT ON COLUMN release_notes.content IS 'Nội dung thay đổi';

COMMENT ON TABLE feedbacks IS 'Góp ý';
COMMENT ON COLUMN feedbacks.id IS 'Mã góp ý';
COMMENT ON COLUMN feedbacks.kind IS 'Loại';
COMMENT ON COLUMN feedbacks.content IS 'Nội dung';
COMMENT ON COLUMN feedbacks.sent_at IS 'Thời điểm gửi';
COMMENT ON COLUMN feedbacks.sender_id IS 'Mã người gửi';

COMMENT ON TABLE feedback_replies IS 'Phản hồi';
COMMENT ON COLUMN feedback_replies.id IS 'Mã phản hồi';
COMMENT ON COLUMN feedback_replies.content IS 'Nội dung';
COMMENT ON COLUMN feedback_replies.sent_at IS 'Thời điểm';
COMMENT ON COLUMN feedback_replies.feedback_id IS 'Mã góp ý';

COMMENT ON TABLE user_roles IS 'Vai trò của người dùng';
COMMENT ON COLUMN user_roles.user_id IS 'Mã người dùng';
COMMENT ON COLUMN user_roles.role_id IS 'Mã vai trò';

COMMENT ON TABLE seen_release_notes IS 'Thông tin cập nhật đã xem';
COMMENT ON COLUMN seen_release_notes.user_id IS 'Mã người dùng';
COMMENT ON COLUMN seen_release_notes.release_note_id IS 'Mã thông tin cập nhật';

COMMENT ON TABLE periods IS 'Đợt khóa luận';
COMMENT ON COLUMN periods.id IS 'Mã đợt khóa luận';
COMMENT ON COLUMN periods.year IS 'Năm học';
COMMENT ON COLUMN periods.extension_months IS 'Số tháng gia hạn';
COMMENT ON COLUMN periods.extension_until IS 'Ngày kết thúc gia hạn';
COMMENT ON COLUMN periods.remind_days IS 'Số ngày nhắc trước hạn';
COMMENT ON COLUMN periods.max_file_mb IS 'Dung lượng tệp tối đa';
COMMENT ON COLUMN periods.ended_on IS 'Ngày kết thúc';

COMMENT ON TABLE rounds IS 'Đợt báo cáo';
COMMENT ON COLUMN rounds.id IS 'Mã đợt báo cáo';
COMMENT ON COLUMN rounds.number IS 'Số thứ tự';
COMMENT ON COLUMN rounds.period_id IS 'Mã đợt khóa luận';

COMMENT ON TABLE deadlines IS 'Lần nộp';
COMMENT ON COLUMN deadlines.id IS 'Mã lần nộp';
COMMENT ON COLUMN deadlines.name IS 'Tên lần nộp';
COMMENT ON COLUMN deadlines.due_at IS 'Hạn nộp';
COMMENT ON COLUMN deadlines.required IS 'Tính bắt buộc';
COMMENT ON COLUMN deadlines.period_id IS 'Mã đợt khóa luận';
COMMENT ON COLUMN deadlines.round_id IS 'Mã đợt báo cáo';

COMMENT ON TABLE enrollments IS 'SV của đợt';
COMMENT ON COLUMN enrollments.id IS 'Mã SV của đợt';
COMMENT ON COLUMN enrollments.student_id IS 'Mã SV';
COMMENT ON COLUMN enrollments.period_id IS 'Mã đợt khóa luận';
COMMENT ON COLUMN enrollments.round_id IS 'Mã đợt báo cáo';

COMMENT ON TABLE announcements IS 'Thông báo';
COMMENT ON COLUMN announcements.id IS 'Mã thông báo';
COMMENT ON COLUMN announcements.title IS 'Tiêu đề';
COMMENT ON COLUMN announcements.content IS 'Nội dung';
COMMENT ON COLUMN announcements.posted_on IS 'Ngày đăng';
COMMENT ON COLUMN announcements.period_id IS 'Mã đợt khóa luận';

COMMENT ON TABLE form_templates IS 'Biểu mẫu';
COMMENT ON COLUMN form_templates.id IS 'Mã biểu mẫu';
COMMENT ON COLUMN form_templates.name IS 'Tên biểu mẫu';
COMMENT ON COLUMN form_templates.file IS 'Tệp';

COMMENT ON TABLE decisions IS 'Quyết định';
COMMENT ON COLUMN decisions.id IS 'Mã quyết định';
COMMENT ON COLUMN decisions.kind IS 'Loại quyết định';
COMMENT ON COLUMN decisions.file IS 'Tệp quyết định';
COMMENT ON COLUMN decisions.uploaded_on IS 'Ngày tải lên';
COMMENT ON COLUMN decisions.period_id IS 'Mã đợt khóa luận';

COMMENT ON TABLE exported_files IS 'Tệp đã xuất';
COMMENT ON COLUMN exported_files.id IS 'Mã tệp đã xuất';
COMMENT ON COLUMN exported_files.name IS 'Tên tệp';
COMMENT ON COLUMN exported_files.kind IS 'Loại';
COMMENT ON COLUMN exported_files.exported_at IS 'Thời điểm xuất';
COMMENT ON COLUMN exported_files.period_id IS 'Mã đợt khóa luận';

COMMENT ON TABLE regulations IS 'Mức quy định';
COMMENT ON COLUMN regulations.id IS 'Mã mức quy định';
COMMENT ON COLUMN regulations.max_paid_topics IS 'Số đề tài tối đa được thanh toán';
COMMENT ON COLUMN regulations.pass_score IS 'Mức điểm đạt';
COMMENT ON COLUMN regulations.effective_on IS 'Ngày áp dụng';

COMMENT ON TABLE remunerations IS 'Thống kê thù lao';
COMMENT ON COLUMN remunerations.id IS 'Mã thống kê thù lao';
COMMENT ON COLUMN remunerations.supervised IS 'Số đề tài hướng dẫn';
COMMENT ON COLUMN remunerations.paid IS 'Số đề tài được thanh toán';
COMMENT ON COLUMN remunerations.chair IS 'Số lần làm Chủ tịch';
COMMENT ON COLUMN remunerations.secretary IS 'Số lần làm Thư ký';
COMMENT ON COLUMN remunerations.reviewer IS 'Số lần làm Ủy viên phản biện';
COMMENT ON COLUMN remunerations.round_id IS 'Mã đợt báo cáo';
COMMENT ON COLUMN remunerations.lecturer_id IS 'Mã GV';

COMMENT ON TABLE regulation_quotas IS 'Số SV hướng dẫn tối đa';
COMMENT ON COLUMN regulation_quotas.regulation_id IS 'Mã mức quy định';
COMMENT ON COLUMN regulation_quotas.degree IS 'Học vị hoặc học hàm';
COMMENT ON COLUMN regulation_quotas.max_students IS 'Số SV tối đa';

COMMENT ON TABLE forms IS 'Mẫu';
COMMENT ON COLUMN forms.id IS 'Mã mẫu';
COMMENT ON COLUMN forms.created_on IS 'Ngày lập';
COMMENT ON COLUMN forms.status IS 'Trạng thái';
COMMENT ON COLUMN forms.completed_file IS 'Tệp lúc hoàn thành';
COMMENT ON COLUMN forms.author_id IS 'Mã người lập';

COMMENT ON TABLE approval_forms IS 'Mẫu cần xác nhận';
COMMENT ON COLUMN approval_forms.id IS 'Mã mẫu';

COMMENT ON TABLE approvals IS 'Xác nhận';
COMMENT ON COLUMN approvals.id IS 'Mã xác nhận';
COMMENT ON COLUMN approvals.level IS 'Cấp';
COMMENT ON COLUMN approvals.result IS 'Kết quả';
COMMENT ON COLUMN approvals.comment IS 'Ý kiến';
COMMENT ON COLUMN approvals.at IS 'Thời điểm';
COMMENT ON COLUMN approvals.form_id IS 'Mã mẫu';
COMMENT ON COLUMN approvals.person_id IS 'Mã người xác nhận';

COMMENT ON TABLE signatures IS 'Chữ ký';
COMMENT ON COLUMN signatures.id IS 'Mã chữ ký';
COMMENT ON COLUMN signatures.image IS 'Ảnh chữ ký';
COMMENT ON COLUMN signatures.signed_at IS 'Thời điểm ký';
COMMENT ON COLUMN signatures.form_id IS 'Mã mẫu';
COMMENT ON COLUMN signatures.person_id IS 'Mã người ký';

COMMENT ON TABLE topics IS 'Đề tài';
COMMENT ON COLUMN topics.id IS 'Mã đề tài';
COMMENT ON COLUMN topics.title IS 'Tên đề tài';
COMMENT ON COLUMN topics.description IS 'Mô tả';
COMMENT ON COLUMN topics.status IS 'Trạng thái duyệt';
COMMENT ON COLUMN topics.comment IS 'Ý kiến của Bộ môn';
COMMENT ON COLUMN topics.period_id IS 'Mã đợt khóa luận';
COMMENT ON COLUMN topics.lecturer_id IS 'Mã GV ra đề tài';
COMMENT ON COLUMN topics.department_id IS 'Mã bộ môn';
COMMENT ON COLUMN topics.student_id IS 'Mã SV đề xuất';

COMMENT ON TABLE registrations IS 'Phiếu đăng ký đề tài';
COMMENT ON COLUMN registrations.id IS 'Mã mẫu';
COMMENT ON COLUMN registrations.transcript IS 'Tệp bảng điểm';
COMMENT ON COLUMN registrations.capable IS 'Xác nhận SV đủ năng lực';
COMMENT ON COLUMN registrations.enrollment_id IS 'Mã SV của đợt';
COMMENT ON COLUMN registrations.topic_id IS 'Mã đề tài';
COMMENT ON COLUMN registrations.invited_lecturer_id IS 'Mã GV được mời';

COMMENT ON TABLE supervisors IS 'Người hướng dẫn';
COMMENT ON COLUMN supervisors.id IS 'Mã người hướng dẫn';
COMMENT ON COLUMN supervisors.role IS 'Vai trò hướng dẫn';
COMMENT ON COLUMN supervisors.paid IS 'Hưởng thù lao';
COMMENT ON COLUMN supervisors.enrollment_id IS 'Mã SV của đợt';
COMMENT ON COLUMN supervisors.lecturer_id IS 'Mã GV';

COMMENT ON TABLE topic_changes IS 'Phiếu thay đổi đề tài';
COMMENT ON COLUMN topic_changes.id IS 'Mã mẫu';
COMMENT ON COLUMN topic_changes.new_title IS 'Tên đề tài mới';
COMMENT ON COLUMN topic_changes.new_description IS 'Mô tả đề tài mới';
COMMENT ON COLUMN topic_changes.enrollment_id IS 'Mã SV của đợt';
COMMENT ON COLUMN topic_changes.topic_id IS 'Mã đề tài';

COMMENT ON TABLE extension_requests IS 'Đơn gia hạn';
COMMENT ON COLUMN extension_requests.id IS 'Mã mẫu';
COMMENT ON COLUMN extension_requests.reason IS 'Lý do gia hạn';
COMMENT ON COLUMN extension_requests.extension_months IS 'Số tháng gia hạn';
COMMENT ON COLUMN extension_requests.extension_until IS 'Ngày kết thúc gia hạn';
COMMENT ON COLUMN extension_requests.enrollment_id IS 'Mã SV của đợt';

COMMENT ON TABLE outlines IS 'Đề cương';
COMMENT ON COLUMN outlines.id IS 'Mã mẫu';
COMMENT ON COLUMN outlines.docx IS 'Tệp .docx';
COMMENT ON COLUMN outlines.pdf IS 'Tệp .pdf';
COMMENT ON COLUMN outlines.revised_docx IS 'Tệp .docx đã chỉnh sửa';
COMMENT ON COLUMN outlines.revised_pdf IS 'Tệp .pdf đã chỉnh sửa';
COMMENT ON COLUMN outlines.weeks IS 'Số tuần thực hiện';
COMMENT ON COLUMN outlines.enrollment_id IS 'Mã SV của đợt';
COMMENT ON COLUMN outlines.council_id IS 'Mã hội đồng';

COMMENT ON TABLE planned_tasks IS 'Công việc dự kiến';
COMMENT ON COLUMN planned_tasks.id IS 'Mã công việc';
COMMENT ON COLUMN planned_tasks.week IS 'Tuần';
COMMENT ON COLUMN planned_tasks.task IS 'Công việc';
COMMENT ON COLUMN planned_tasks.note IS 'Ghi chú';
COMMENT ON COLUMN planned_tasks.outline_id IS 'Mã đề cương';

COMMENT ON TABLE progress_reports IS 'Báo cáo tiến độ';
COMMENT ON COLUMN progress_reports.id IS 'Mã báo cáo tiến độ';
COMMENT ON COLUMN progress_reports.sent_on IS 'Ngày gửi';
COMMENT ON COLUMN progress_reports.work_done IS 'Nội dung đã làm';
COMMENT ON COLUMN progress_reports.problems IS 'Vấn đề gặp phải';
COMMENT ON COLUMN progress_reports.percent IS 'Phần trăm tiến độ';
COMMENT ON COLUMN progress_reports.comment IS 'Góp ý của GVHD';
COMMENT ON COLUMN progress_reports.enrollment_id IS 'Mã SV của đợt';

COMMENT ON TABLE completed_tasks IS 'Công việc đã hoàn thành';
COMMENT ON COLUMN completed_tasks.report_id IS 'Mã báo cáo tiến độ';
COMMENT ON COLUMN completed_tasks.task_id IS 'Mã công việc';

COMMENT ON TABLE report_files IS 'Tệp đính kèm của báo cáo tiến độ';
COMMENT ON COLUMN report_files.id IS 'Mã tệp đính kèm';
COMMENT ON COLUMN report_files.name IS 'Tên tệp';
COMMENT ON COLUMN report_files.file IS 'Tệp';
COMMENT ON COLUMN report_files.report_id IS 'Mã báo cáo tiến độ';

COMMENT ON TABLE councils IS 'Hội đồng';
COMMENT ON COLUMN councils.id IS 'Mã hội đồng';
COMMENT ON COLUMN councils.meets_at IS 'Thời gian họp';
COMMENT ON COLUMN councils.place IS 'Địa điểm họp';
COMMENT ON COLUMN councils.period_id IS 'Mã đợt khóa luận';

COMMENT ON TABLE outline_councils IS 'Hội đồng thông qua đề cương';
COMMENT ON COLUMN outline_councils.id IS 'Mã hội đồng';

COMMENT ON TABLE grading_councils IS 'Hội đồng chấm';
COMMENT ON COLUMN grading_councils.id IS 'Mã hội đồng';
COMMENT ON COLUMN grading_councils.thesis_id IS 'Mã khóa luận';

COMMENT ON TABLE council_members IS 'Thành viên hội đồng';
COMMENT ON COLUMN council_members.id IS 'Mã thành viên hội đồng';
COMMENT ON COLUMN council_members.duty IS 'Nhiệm vụ';
COMMENT ON COLUMN council_members.ballot_duty IS 'Nhiệm vụ trong ban kiểm phiếu';
COMMENT ON COLUMN council_members.council_id IS 'Mã hội đồng';
COMMENT ON COLUMN council_members.lecturer_id IS 'Mã GV';

COMMENT ON TABLE outline_reviews IS 'Phiếu nhận xét đề cương';
COMMENT ON COLUMN outline_reviews.id IS 'Mã mẫu';
COMMENT ON COLUMN outline_reviews.remarks IS 'Nhận xét về nội dung';
COMMENT ON COLUMN outline_reviews.other IS 'Ý kiến khác';
COMMENT ON COLUMN outline_reviews.title_opinion IS 'Kết luận về tên đề tài';
COMMENT ON COLUMN outline_reviews.conclusion IS 'Kết luận về nội dung';
COMMENT ON COLUMN outline_reviews.outline_id IS 'Mã đề cương';

COMMENT ON TABLE outline_minutes IS 'Biên bản thông qua đề cương';
COMMENT ON COLUMN outline_minutes.id IS 'Mã mẫu';
COMMENT ON COLUMN outline_minutes.progress IS 'Tiến trình họp';
COMMENT ON COLUMN outline_minutes.title_opinion IS 'Kết luận về tên đề tài';
COMMENT ON COLUMN outline_minutes.content_opinion IS 'Kết luận về nội dung';
COMMENT ON COLUMN outline_minutes.conclusion IS 'Kết luận';
COMMENT ON COLUMN outline_minutes.allow_resubmit IS 'Cho nộp lại';
COMMENT ON COLUMN outline_minutes.outline_id IS 'Mã đề cương';

COMMENT ON TABLE theses IS 'Khóa luận';
COMMENT ON COLUMN theses.id IS 'Mã khóa luận';
COMMENT ON COLUMN theses.docx IS 'Tệp .docx';
COMMENT ON COLUMN theses.pdf IS 'Tệp .pdf';
COMMENT ON COLUMN theses.submitted_at IS 'Ngày nộp';
COMMENT ON COLUMN theses.enrollment_id IS 'Mã SV của đợt';
COMMENT ON COLUMN theses.round_id IS 'Mã đợt báo cáo';

COMMENT ON TABLE scan_results IS 'Kết quả quét';
COMMENT ON COLUMN scan_results.id IS 'Mã kết quả quét';
COMMENT ON COLUMN scan_results.file IS 'Tệp kết quả';
COMMENT ON COLUMN scan_results.percent IS 'Tỷ lệ trùng lặp';
COMMENT ON COLUMN scan_results.result IS 'Kết quả';
COMMENT ON COLUMN scan_results.thesis_id IS 'Mã khóa luận';

COMMENT ON TABLE supervisor_reviews IS 'Nhận xét của GVHD';
COMMENT ON COLUMN supervisor_reviews.id IS 'Mã mẫu';
COMMENT ON COLUMN supervisor_reviews.attitude IS 'Tinh thần thái độ';
COMMENT ON COLUMN supervisor_reviews.criteria IS 'Đánh giá theo tiêu chí';
COMMENT ON COLUMN supervisor_reviews.overall IS 'Đánh giá chung';
COMMENT ON COLUMN supervisor_reviews.conclusion IS 'Kết luận';
COMMENT ON COLUMN supervisor_reviews.thesis_id IS 'Mã khóa luận';

COMMENT ON TABLE defence_requests IS 'Đơn xin bảo vệ';
COMMENT ON COLUMN defence_requests.id IS 'Mã mẫu';
COMMENT ON COLUMN defence_requests.thesis_id IS 'Mã khóa luận';

COMMENT ON TABLE reviewer_reviews IS 'Nhận xét của phản biện';
COMMENT ON COLUMN reviewer_reviews.id IS 'Mã mẫu';
COMMENT ON COLUMN reviewer_reviews.presentation IS 'Nhận xét về hình thức';
COMMENT ON COLUMN reviewer_reviews.content IS 'Nhận xét về nội dung và kết quả';
COMMENT ON COLUMN reviewer_reviews.other IS 'Nhận xét khác';
COMMENT ON COLUMN reviewer_reviews.questions IS 'Câu hỏi';
COMMENT ON COLUMN reviewer_reviews.recommends_defence IS 'Đề nghị cho bảo vệ';
COMMENT ON COLUMN reviewer_reviews.council_id IS 'Mã hội đồng chấm';

COMMENT ON TABLE defence_minutes IS 'Biên bản đánh giá';
COMMENT ON COLUMN defence_minutes.id IS 'Mã mẫu';
COMMENT ON COLUMN defence_minutes.present_count IS 'Số thành viên có mặt';
COMMENT ON COLUMN defence_minutes.absent_members IS 'Thành viên vắng';
COMMENT ON COLUMN defence_minutes.progress IS 'Diễn tiến buổi bảo vệ';
COMMENT ON COLUMN defence_minutes.contributions IS 'Đóng góp của khóa luận';
COMMENT ON COLUMN defence_minutes.other IS 'Ý kiến khác';
COMMENT ON COLUMN defence_minutes.council_id IS 'Mã hội đồng chấm';
COMMENT ON COLUMN defence_minutes.delegate_id IS 'Mã thành viên được ủy quyền';

COMMENT ON TABLE ballot_minutes IS 'Biên bản kiểm phiếu';
COMMENT ON COLUMN ballot_minutes.id IS 'Mã mẫu';
COMMENT ON COLUMN ballot_minutes.issued IS 'Số phiếu đã phát';
COMMENT ON COLUMN ballot_minutes.unused IS 'Số phiếu không dùng';
COMMENT ON COLUMN ballot_minutes.valid_count IS 'Số phiếu hợp lệ';
COMMENT ON COLUMN ballot_minutes.invalid_count IS 'Số phiếu không hợp lệ';
COMMENT ON COLUMN ballot_minutes.average IS 'Điểm trung bình';
COMMENT ON COLUMN ballot_minutes.council_id IS 'Mã hội đồng chấm';

COMMENT ON TABLE ballots IS 'Phiếu chấm';
COMMENT ON COLUMN ballots.id IS 'Mã phiếu chấm';
COMMENT ON COLUMN ballots.score IS 'Điểm';
COMMENT ON COLUMN ballots.valid IS 'Tính hợp lệ';
COMMENT ON COLUMN ballots.minutes_id IS 'Mã biên bản kiểm phiếu';
COMMENT ON COLUMN ballots.member_id IS 'Mã thành viên hội đồng';

COMMENT ON TABLE revision_confirmations IS 'Bản xác nhận chỉnh sửa';
COMMENT ON COLUMN revision_confirmations.id IS 'Mã mẫu';
COMMENT ON COLUMN revision_confirmations.changes IS 'Các ý chính đã sửa';
COMMENT ON COLUMN revision_confirmations.thesis_id IS 'Mã khóa luận';

COMMENT ON TABLE final_versions IS 'Bản hoàn chỉnh';
COMMENT ON COLUMN final_versions.id IS 'Mã bản hoàn chỉnh';
COMMENT ON COLUMN final_versions.docx IS 'Tệp .docx';
COMMENT ON COLUMN final_versions.pdf IS 'Tệp .pdf';
COMMENT ON COLUMN final_versions.source_file IS 'Tệp mã nguồn';
COMMENT ON COLUMN final_versions.source_url IS 'Đường dẫn mã nguồn';
COMMENT ON COLUMN final_versions.submitted_at IS 'Ngày nộp';
COMMENT ON COLUMN final_versions.thesis_id IS 'Mã khóa luận';

COMMENT ON TABLE student_snapshots IS 'Bản lưu SV';
COMMENT ON COLUMN student_snapshots.period_id IS 'Mã đợt khóa luận';
COMMENT ON COLUMN student_snapshots.student_id IS 'Mã SV';
COMMENT ON COLUMN student_snapshots.name IS 'Họ tên';
COMMENT ON COLUMN student_snapshots.email IS 'Email';
COMMENT ON COLUMN student_snapshots.phone IS 'Điện thoại';
COMMENT ON COLUMN student_snapshots.address IS 'Địa chỉ liên lạc';
COMMENT ON COLUMN student_snapshots.code IS 'Mã số';
COMMENT ON COLUMN student_snapshots.birthday IS 'Ngày sinh';
COMMENT ON COLUMN student_snapshots.birthplace IS 'Nơi sinh';
COMMENT ON COLUMN student_snapshots.course IS 'Khóa';
COMMENT ON COLUMN student_snapshots.class_name IS 'Lớp';
COMMENT ON COLUMN student_snapshots.program IS 'Hệ đào tạo';
COMMENT ON COLUMN student_snapshots.major_id IS 'Mã ngành';

COMMENT ON TABLE lecturer_snapshots IS 'Bản lưu GV';
COMMENT ON COLUMN lecturer_snapshots.period_id IS 'Mã đợt khóa luận';
COMMENT ON COLUMN lecturer_snapshots.lecturer_id IS 'Mã GV';
COMMENT ON COLUMN lecturer_snapshots.name IS 'Họ tên';
COMMENT ON COLUMN lecturer_snapshots.email IS 'Email';
COMMENT ON COLUMN lecturer_snapshots.phone IS 'Điện thoại';
COMMENT ON COLUMN lecturer_snapshots.address IS 'Địa chỉ liên lạc';
COMMENT ON COLUMN lecturer_snapshots.title IS 'Học hàm';
COMMENT ON COLUMN lecturer_snapshots.degree IS 'Học vị';
COMMENT ON COLUMN lecturer_snapshots.workplace IS 'Đơn vị công tác';
COMMENT ON COLUMN lecturer_snapshots.department_id IS 'Mã bộ môn';

COMMENT ON TABLE major_snapshots IS 'Bản lưu ngành';
COMMENT ON COLUMN major_snapshots.period_id IS 'Mã đợt khóa luận';
COMMENT ON COLUMN major_snapshots.major_id IS 'Mã ngành';
COMMENT ON COLUMN major_snapshots.name IS 'Tên ngành';

COMMENT ON TABLE department_snapshots IS 'Bản lưu bộ môn';
COMMENT ON COLUMN department_snapshots.period_id IS 'Mã đợt khóa luận';
COMMENT ON COLUMN department_snapshots.department_id IS 'Mã bộ môn';
COMMENT ON COLUMN department_snapshots.name IS 'Tên bộ môn';
