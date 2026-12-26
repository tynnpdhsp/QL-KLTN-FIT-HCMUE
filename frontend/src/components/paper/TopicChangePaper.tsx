import type { ChangeForm } from "../../model/change";
import { together } from "../../model/form";
import { Line, Paper, Text } from "./Paper";
import { Opinions, StudentLines } from "./Shared";
import type { PaperProps } from "./signers";

export function TopicChangePaper({ form, draft }: PaperProps<ChangeForm>) {
  const guides = <Line>Giảng viên hướng dẫn: {together(form.supervisors.map((item) => item.name))}</Line>;
  return (
    <Paper
      title={
        <>
          PHIẾU ĐĂNG KÍ
          <br />
          THAY ĐỔI ĐỀ TÀI KHÓA LUẬN TỐT NGHIỆP
        </>
      }
    >
      <StudentLines student={form.student} />
      <Line>Tên đề tài đã đăng kí thực hiện: {form.topic.title}</Line>
      {guides}
      <div className="text-center">
        <Text>
          <b>Nội dung xin thay đổi</b>
        </Text>
      </div>
      <Line>Tên đề tài mới: {form.content.new_title}</Line>
      {guides}
      <Opinions form={form} draft={draft} />
    </Paper>
  );
}
