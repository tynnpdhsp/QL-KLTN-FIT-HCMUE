import { together } from "../../model/form";
import { Line, Pair, Paper, Text } from "./Paper";
import { Opinions, StudentLines } from "./Shared";
import type { PaperProps } from "./signers";

export function RegistrationPaper({ form, draft }: PaperProps) {
  const { supervisors } = form;
  return (
    <Paper title="PHIẾU ĐĂNG KÍ ĐỀ TÀI KHÓA LUẬN TỐT NGHIỆP">
      <StudentLines student={form.student} />
      <Text>Tôi đăng kí thực hiện đề tài khóa luận tốt nghiệp như sau:</Text>
      <Line>1. Tên đề tài: {form.topic.title}</Line>
      <Line>2. Giảng viên hướng dẫn: {together(supervisors.map((item) => item.name))}</Line>
      <Line>- Đơn vị công tác: {together(supervisors.map((item) => item.workplace))}</Line>
      <Line>Địa chỉ liên lạc: {together(supervisors.map((item) => item.address))}</Line>
      <Pair>
        <Line>Điện thoại: {together(supervisors.map((item) => item.phone))}</Line>
        <Line>E-mail: {together(supervisors.map((item) => item.email))}</Line>
      </Pair>
      <Opinions form={form} draft={draft} />
      <p className="mt-5 text-[0.86em] italic">
        <b>Ghi chú</b>: Phần đăng kí tên đề tài và GVHD, sinh viên có thể ghi hoặc để trống.
      </p>
    </Paper>
  );
}
