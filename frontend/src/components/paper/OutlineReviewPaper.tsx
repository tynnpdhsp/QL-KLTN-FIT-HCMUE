import { Square, SquareCheck } from "lucide-react";
import { together } from "../../model/form";
import { CONCLUSIONS, CRITERIA, type ReviewForm } from "../../model/outline";
import { Line, Pair, Paper, SignCell, SignedDay, SignGrid, Text } from "./Paper";
import { dayOf } from "./Shared";
import { authorOf } from "./signers";

export function Conclusions({ chosen }: { chosen: string | null }) {
  return (
    <ul className="ml-[3em]">
      {CONCLUSIONS.map((item) => {
        const Box = item === chosen ? SquareCheck : Square;
        return (
          <li key={item} className="mt-[0.32em] flex gap-1.5">
            <Box aria-label={item === chosen ? "Đã chọn" : "Không chọn"} className="mt-[0.12em] size-[1.1em] shrink-0" />
            {item}
          </li>
        );
      })}
    </ul>
  );
}

export function OutlineReviewPaper({ form }: { form: ReviewForm }) {
  const { student, content } = form;
  const { reviewer, remarks, other, title_opinion, conclusion } = content;
  return (
    <Paper title="PHIẾU NHẬN XÉT ĐỀ CƯƠNG KHOÁ LUẬN TỐT NGHIỆP">
      <Line>Họ và tên sinh viên: {student.name}</Line>
      <Pair>
        <Line>Chương trình đào tạo {student.major}</Line>
        <Line>Mã sinh viên: {student.code}</Line>
      </Pair>
      <Line>Tên đề tài: {form.topic.title}</Line>
      <Line>Giảng viên hướng dẫn: {together(form.supervisors.map((item) => item.name))}</Line>
      <Line>
        Người nhận xét <i className="text-[0.86em]">(ghi rõ học hàm, học vị, họ và tên)</i>: {reviewer.name}
      </Line>
      <Line>Cơ quan công tác: {reviewer.workplace}</Line>
      <p className="mt-[0.6em] text-center text-[1.08em] font-bold">Ý KIẾN NHẬN XÉT</p>
      <Text>
        <b>1. Nhận xét về nội dung đề cương</b>
      </Text>
      {CRITERIA.map((item, index) => (
        <div key={item} className="ml-[1.2em]">
          <Text>
            1.{index + 1}. {item}
          </Text>
          {remarks[index] && <p className="ml-[1.9em] whitespace-pre-line">{remarks[index]}</p>}
        </div>
      ))}
      <Text>
        <b>2. Những ý kiến khác</b>
      </Text>
      {other && <p className="ml-[3.1em] whitespace-pre-line">{other}</p>}
      <Text>
        <b>3. Kết luận</b>
      </Text>
      <div className="ml-[1.2em]">
        <Text>3.1. Về tên đề tài: {title_opinion}</Text>
        <Text>3.2. Về nội dung:</Text>
      </div>
      <Conclusions chosen={conclusion} />
      <SignedDay>{dayOf(form)}</SignedDay>
      <SignGrid>
        <span className="hidden @lg:block" />
        <SignCell title="NGƯỜI NHẬN XÉT" signers={authorOf(form, reviewer.name.replace(/^\S+\. /, ""))} />
      </SignGrid>
    </Paper>
  );
}
