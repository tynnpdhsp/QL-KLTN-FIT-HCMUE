import type { ExtensionForm } from "../../model/extension";
import { together } from "../../model/form";
import { twoDigitDate } from "../../utils/format";
import { Line, Pair, Paper, SignCell, SignedDay, SignGrid, Text } from "./Paper";
import { dayOf } from "./Shared";
import { authorOf, awaits, levelsOf, type PaperProps, signersOf } from "./signers";

export function ExtensionPaper({ form, draft }: PaperProps<ExtensionForm>) {
  const { student, content } = form;
  const guides = levelsOf(form, "GVHD chính", "GVHD phụ");
  const dean = levelsOf(form, "BCN Khoa");
  return (
    <Paper
      title={
        <>
          ĐƠN ĐĂNG KÝ GIA HẠN THỜI GIAN THỰC HIỆN
          <br />
          KHÓA LUẬN TỐT NGHIỆP
        </>
      }
    >
      <div className="grid grid-cols-[auto_1fr] gap-x-[1.4em]">
        <Text>Kính gửi:</Text>
        <Text>
          - Phòng Đào tạo;
          <br />- Khoa Công nghệ Thông tin
          <br />- GVHD: {together(form.supervisors.map((item) => item.name))}
        </Text>
      </div>
      <Pair>
        <Line>Tôi tên: {student.name}</Line>
        <Line>MSSV: {student.code}</Line>
      </Pair>
      <Line>Điện thoại liên lạc: {student.phone}</Line>
      <Pair>
        <Line>Hiện là sinh viên khoá {student.course}</Line>
        <Line>Lớp {student.class_name}</Line>
        <Line>Ngành {student.major}</Line>
        <Line>Hệ Đào tạo {student.program}</Line>
      </Pair>
      <Text>Tôi đang thực hiện khóa luận tốt nghiệp với tên đề tài đã đăng ký là:</Text>
      <Text>{form.topic.title}</Text>
      <Text>
        Nay tôi làm đơn này kính gửi Giảng viên hướng dẫn, Khoa Công nghệ Thông tin, và Phòng Đào tạo xem xét và cho phép chúng tôi điều chỉnh gia
        hạn thời gian thực hiện Khóa luận tốt nghiệp thêm {String(content.months).padStart(2, "0")} tháng đến hết ngày {twoDigitDate(content.until)} và
        thực hiện báo cáo Khóa luận tốt nghiệp vào đợt 2.
      </Text>
      <Text>Lý do gia hạn thời gian thực hiện:</Text>
      <Text>{content.reason}</Text>
      <Text>Xin chân thành cảm ơn.</Text>
      <SignedDay>{dayOf(form)}</SignedDay>
      <SignGrid>
        <SignCell title="Ý kiến của người hướng dẫn" signers={signersOf(guides)} active={awaits(form, guides)} draft={draft} />
        <SignCell title="Sinh viên" signers={authorOf(form, student.name)} />
        <SignCell title="Ý kiến của Khoa" signers={signersOf(dean)} active={awaits(form, dean)} draft={draft} />
        <SignCell title="Ý kiến của Phòng Đào tạo" signers={[]} />
      </SignGrid>
    </Paper>
  );
}
