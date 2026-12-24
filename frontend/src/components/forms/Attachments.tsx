import { isBallotMinutes } from "../../model/ballot";
import { type FormDetail, filePath } from "../../model/form";
import { FAILED, isMinutes, resubmitNote } from "../../model/outline";
import { score } from "../../utils/format";
import { type Fact, FactStrip } from "../FactStrip";
import { FileLink } from "../files";
import { Panel } from "../Panel";
import { SourceFiles } from "./SourceFiles";

const FILE_LABELS: Record<string, string> = { transcript: "Bảng điểm", docx: "Tệp .docx", pdf: "Tệp .pdf" };

function ownFacts(form: FormDetail): Fact[] {
  if (isMinutes(form)) {
    const { outline_id, conclusion, allow_resubmit } = form.content;
    return [
      { label: "Đề cương", value: <SourceFiles name="Đề cương" path={`forms/${outline_id}`} />, wide: true },
      ...(conclusion === FAILED ? [{ label: "Nộp lại", value: resubmitNote(allow_resubmit), wide: true }] : []),
    ];
  }
  if (isBallotMinutes(form)) {
    const { thesis_id, ballots } = form.content;
    const scores = (
      <ul className="space-y-1">
        {ballots.map((item) => (
          <li key={item.member_id} className="flex justify-between gap-3">
            <span>
              {item.name}, <span className="text-soft">{item.duty}</span>
            </span>
            <span className="font-medium whitespace-nowrap tabular-nums">{item.valid ? score(item.score) : "Không hợp lệ"}</span>
          </li>
        ))}
      </ul>
    );
    return [
      { label: "Khóa luận", value: <SourceFiles name="Khóa luận" path={`theses/${thesis_id}`} />, wide: true },
      { label: "Điểm của từng thành viên", value: scores, wide: true },
    ];
  }
  return [];
}

export function Attachments({ form }: { form: FormDetail }) {
  return (
    <Panel title="Kèm theo">
      <FactStrip
        items={[
          ...form.files.map((file) => ({
            label: FILE_LABELS[file.key] ?? `${form.code} đã ký`,
            value: <FileLink href={filePath(form, file)} name={file.name} />,
            wide: true,
          })),
          ...ownFacts(form),
          { label: "Mô tả đề tài", value: <span className="whitespace-pre-line">{form.topic.description}</span>, wide: true },
          { label: "Bộ môn phụ trách", value: form.topic.department, wide: true },
          ...form.supervisors.map((item) => ({ label: item.role, value: [item.name, item.degree].filter(Boolean).join(", "), wide: true })),
        ]}
      />
    </Panel>
  );
}
