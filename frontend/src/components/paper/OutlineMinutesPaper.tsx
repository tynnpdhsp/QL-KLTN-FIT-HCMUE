import { Square, SquareCheck } from "lucide-react";
import { together } from "../../model/form";
import { CONCLUSIONS, type MinutesForm } from "../../model/outline";
import { timeOnDay } from "../../utils/format";
import { Line, Pair, Paper, SignCell, SignedDay, SignGrid, Text } from "./Paper";
import { dayOf } from "./Shared";
import { authorOf, awaits, levelsOf, type PaperProps, signersOf } from "./signers";

export function OutlineMinutesPaper({ form, draft }: PaperProps<MinutesForm>) {
  const { student, content } = form;
  const holders = (duty: string) => together(content.members.filter((item) => item.duty === duty).map((item) => item.name));
  const chair = levelsOf(form, "Chủ tịch hội đồng");
  return (
    <Paper title="BIÊN BẢN THÔNG QUA ĐỀ CƯƠNG KHOÁ LUẬN TỐT NGHIỆP">
      <Text>
        <b>1. THÔNG TIN CHUNG</b>
      </Text>
      <Line>Họ và tên sinh viên: {student.name}</Line>
      <Pair>
        <Line>Chương trình đào tạo {student.major}</Line>
        <Line>Mã sinh viên: {student.code}</Line>
      </Pair>
      <Line>Tên đề tài: {form.topic.title}</Line>
      <Line>Giảng viên hướng dẫn: {together(form.supervisors.map((item) => item.name))}</Line>
      <Pair>
        <Line>Thời gian {timeOnDay(content.meets_at)}</Line>
        <Line>Địa điểm: {content.place}</Line>
      </Pair>
      <Text>Hội đồng thông qua đề cương khoá luận tốt nghiệp gồm:</Text>
      <Line>Chủ tịch: {holders("Chủ tịch")}</Line>
      <Line>Thư kí: {holders("Thư ký")}</Line>
      <Line>Uỷ viên: {holders("Ủy viên")}</Line>
      <Text>
        <b>2. TIẾN TRÌNH HỌP THÔNG QUA ĐỀ CƯƠNG</b>{" "}
        <span className="text-[0.86em]">(Thư kí ghi đầy đủ và chi tiết tiến trình buổi họp)</span>
      </Text>
      <Text>{content.progress}</Text>
      <Text>
        <b>3. KẾT LUẬN</b>
      </Text>
      <Text indent>- Về tên đề tài: {content.title_opinion}</Text>
      <Text indent>- Về nội dung: {content.content_opinion}</Text>
      <Text indent>
        <b>Kết luận:</b>
      </Text>
      <ul className="ml-[3em]">
        {CONCLUSIONS.map((item) => {
          const Box = item === content.conclusion ? SquareCheck : Square;
          return (
            <li key={item} className="mt-[0.32em] flex gap-1.5">
              <Box aria-label={item === content.conclusion ? "Đã chọn" : "Không chọn"} className="mt-[0.12em] size-[1.1em] shrink-0" />
              {item}
            </li>
          );
        })}
      </ul>
      <SignedDay>{dayOf(form)}</SignedDay>
      <SignGrid>
        <SignCell title="Thư kí Hội đồng" signers={authorOf(form, holders("Thư ký"))} />
        <SignCell title="Chủ tịch Hội đồng" signers={signersOf(chair)} active={awaits(form, chair)} draft={draft} silent />
      </SignGrid>
    </Paper>
  );
}
