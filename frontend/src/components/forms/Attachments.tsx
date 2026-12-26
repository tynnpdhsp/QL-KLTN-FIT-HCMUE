import { isBallotMinutes } from "../../model/ballot";
import { isTopicChange } from "../../model/change";
import { type FormDetail, filePath } from "../../model/form";
import { FAILED, isMinutes, isOutline, isReview, resubmitNote, sourceLabel } from "../../model/outline";
import { score } from "../../utils/format";
import { type Fact, FactStrip } from "../FactStrip";
import { FileLink } from "../files";
import { Panel } from "../Panel";
import { OutlineFiles, SourceFiles } from "./SourceFiles";

function fileLabel(form: FormDetail, key: string): string {
  if (isOutline(form)) {
    return sourceLabel(key);
  }
  return key === "transcript" ? "Bảng điểm" : `${form.code} đã ký`;
}

function ownFacts(form: FormDetail): Fact[] {
  if (isTopicChange(form)) {
    const description = <span className="whitespace-pre-line">{form.content.new_description}</span>;
    return [{ label: "Mô tả đề tài mới", value: description, wide: true }];
  }
  if (isReview(form)) {
    return [{ label: "Đề cương", value: <OutlineFiles outline={form.content.outline_id} hearing={form.content.hearing} />, wide: true }];
  }
  if (isMinutes(form)) {
    const { outline_id, hearing, conclusion, allow_resubmit } = form.content;
    return [
      { label: "Đề cương", value: <OutlineFiles outline={outline_id} hearing={hearing} />, wide: true },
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
            label: fileLabel(form, file.key),
            value: <FileLink href={filePath(form, file)} name={file.name} />,
            wide: true,
          })),
          ...ownFacts(form),
          { label: isTopicChange(form) ? "Mô tả đề tài đã đăng ký" : "Mô tả đề tài", value: <span className="whitespace-pre-line">{form.topic.description}</span>, wide: true },
          { label: "Bộ môn phụ trách", value: form.topic.department, wide: true },
          ...form.supervisors.map((item) => ({ label: item.role, value: [item.name, item.degree].filter(Boolean).join(", "), wide: true })),
        ]}
      />
    </Panel>
  );
}
