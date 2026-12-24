import type { BallotForm } from "../../model/ballot";
import { together } from "../../model/form";
import { score, timeOnDay } from "../../utils/format";
import { Line, Pair, Paper, SignCell, SignedDay, SignGrid, Text } from "./Paper";
import { dayOf } from "./Shared";
import { authorOf, awaits, levelsOf, type PaperProps, signersOf } from "./signers";

export function BallotMinutesPaper({ form, draft }: PaperProps<BallotForm>) {
  const { student, content } = form;
  const holders = (duty: string) => together(content.ballots.filter((item) => item.ballot_duty === duty).map((item) => item.name));
  const head = levelsOf(form, "Trưởng ban kiểm phiếu");
  const cell = "border border-[#333333] px-2 py-[0.25em] text-center";
  return (
    <Paper title="BIÊN BẢN KIỂM PHIẾU HỘI ĐỒNG CHẤM KHOÁ LUẬN TỐT NGHIỆP">
      <Line>Họ và tên sinh viên: {student.name}</Line>
      <Pair>
        <Line>Ngành đào tạo {student.major}</Line>
        <Line>Mã sinh viên: {student.code}</Line>
      </Pair>
      <Line>Tên đề tài: {form.topic.title}</Line>
      <Line>Người hướng dẫn: {together(form.supervisors.map((item) => item.name))}</Line>
      <Line>Địa điểm bảo vệ: {content.place}</Line>
      <Line>Thời gian bảo vệ (giờ/ngày): {timeOnDay(content.meets_at)}</Line>
      <Text>Hội đồng đã bầu ban kiểm phiếu bao gồm:</Text>
      <Line indent>1. Trưởng ban: {holders("Trưởng ban")}</Line>
      <Line indent>2. Thư kí: {holders("Thư ký")}</Line>
      <Line>Số phiếu đã phát cho các thành viên: {content.issued}</Line>
      <Line>Số phiếu còn lại không dùng: {content.unused}</Line>
      <Text>
        <b>Kết quả bỏ phiếu đánh giá luận văn như sau</b>:
      </Text>
      <Line indent>- Số phiếu hợp lệ: {content.valid_count}</Line>
      <Line indent>- Số phiếu không hợp lệ: {content.invalid_count}</Line>
      <Text indent>- Kết quả:</Text>
      <div className="mt-2 @lg:ml-[2em]">
        <table className="w-full border-collapse">
          <thead>
            <tr>
              <td className={`${cell} w-[34%]`} />
              <th className={`${cell} w-[20%]`}>Điểm số</th>
              <th className={cell}>Điểm chữ</th>
            </tr>
          </thead>
          <tbody>
            {content.ballots.map((item, index) => (
              <tr key={item.member_id}>
                <td className={cell}>Phiếu {index + 1}</td>
                <td className={cell}>{item.valid ? score(item.score) : "–"}</td>
                <td className={cell}>{item.valid ? item.words : "Không hợp lệ"}</td>
              </tr>
            ))}
            <tr className="font-bold">
              <td className={cell}>
                Điểm trung bình
                <i className="block text-[0.8em] font-normal">(Lấy đến 1 chữ số thập phân)</i>
              </td>
              <td className={cell}>{score(content.average)}</td>
              <td className={cell}>{content.average_words}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <SignedDay>{dayOf(form)}</SignedDay>
      <SignGrid>
        <SignCell
          title="TRƯỞNG BAN KIỂM PHIẾU"
          note="(Kí và ghi rõ họ tên)"
          signers={signersOf(head)}
          active={awaits(form, head)}
          draft={draft}
          silent
        />
        <SignCell title="THƯ KÍ BAN KIỂM PHIẾU" note="(Kí và ghi rõ họ tên)" signers={authorOf(form, holders("Thư ký"))} />
      </SignGrid>
    </Paper>
  );
}
