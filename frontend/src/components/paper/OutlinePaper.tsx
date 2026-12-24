import { together } from "../../model/form";
import type { OutlineForm } from "../../model/outline";
import { Line, Paper, Text } from "./Paper";
import { Opinions, StudentLines } from "./Shared";
import type { PaperProps } from "./signers";

export function OutlinePaper({ form, draft }: PaperProps<OutlineForm>) {
  const { weeks, tasks } = form.content;
  const cell = "border border-[#333333] px-2 py-[0.25em]";
  return (
    <Paper title="ĐỀ CƯƠNG KHÓA LUẬN TỐT NGHIỆP">
      <Text>
        <b>I. Phần thông tin chung</b>
      </Text>
      <StudentLines student={form.student} />
      <Line>
        <b>Tên đề tài</b>: {form.topic.title}
      </Line>
      <Line>
        <b>Giảng viên hướng dẫn</b>: {together(form.supervisors.map((item) => item.name))}
      </Line>
      <Text>
        <b>II. Nội dung đề cương</b>
      </Text>
      <Text indent>Theo tệp đính kèm.</Text>
      <Text>
        <b>KẾ HOẠCH THỰC HIỆN</b>
      </Text>
      <Text indent>Khóa luận tốt nghiệp trong {weeks ?? "……"} tuần, cụ thể</Text>
      <table className="mt-2 w-full border-collapse">
        <thead>
          <tr>
            <th className={`${cell} w-[17%] whitespace-nowrap`}>Tuần</th>
            <th className={cell}>Công việc dự kiến</th>
            <th className={`${cell} w-[33%]`}>Ghi chú</th>
          </tr>
        </thead>
        <tbody>
          {tasks.map((item, index) => (
            <tr key={index} className="align-top">
              <td className={`${cell} text-center whitespace-nowrap`}>{item.week}</td>
              <td className={`${cell} whitespace-pre-line`}>{item.task}</td>
              <td className={`${cell} whitespace-pre-line`}>{item.note}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <Opinions form={form} draft={draft} />
    </Paper>
  );
}
