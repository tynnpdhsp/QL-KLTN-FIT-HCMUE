import { isBallotMinutes } from "../../model/ballot";
import type { FormDetail } from "../../model/form";
import { FAILED, isMinutes, isOutline, type MinutesForm, type OutlineForm, type PlannedTask, resubmitNote } from "../../model/outline";
import { dateTime } from "../../utils/format";
import { FactStrip } from "../FactStrip";
import { FileLink } from "../files";
import { type Column, Table } from "../Table";
import { BallotContent } from "./BallotContent";
import { Section } from "./FormSheet";

const COLUMNS: Column<PlannedTask>[] = [
  { title: "Tuần", align: "center", width: "17%", render: (row) => <span className="tabular-nums">{row.week}</span> },
  { title: "Công việc dự kiến", render: (row) => <span className="text-right whitespace-pre-line sm:text-left">{row.task}</span> },
  { title: "Ghi chú", width: "30%", render: (row) => <span className="text-right whitespace-pre-line sm:text-left">{row.note || "–"}</span> },
];

function Plan({ form }: { form: OutlineForm }) {
  const { weeks, tasks } = form.content;
  return (
    <Section title="Kế hoạch thực hiện" extra={weeks && <span className="text-soft">{weeks} tuần</span>}>
      <div className="-mx-4 -mb-5 border-t border-line-soft sm:-mx-6 sm:[--edge:24px]">
        <Table columns={COLUMNS} rows={tasks} rowKey={(row) => tasks.indexOf(row)} empty="Chưa có công việc nào" />
      </div>
    </Section>
  );
}

export function Meeting({ form }: { form: MinutesForm }) {
  const { outline_id, meets_at, place, members } = form.content;
  const duties = [...new Set(members.map((item) => item.duty))];
  return (
    <Section title="Buổi họp">
      <FactStrip
        items={[
          { label: "Thời gian", value: dateTime(meets_at) },
          { label: "Địa điểm", value: place },
          ...duties.map((duty) => ({
            label: duty,
            value: members
              .filter((item) => item.duty === duty)
              .map((item) => item.name)
              .join("; "),
          })),
          {
            label: "Đề cương",
            value: (
              <span className="flex flex-wrap gap-x-5 gap-y-1">
                <FileLink href={`forms/${outline_id}/files/docx`} name="Đề cương .docx" />
                <FileLink href={`forms/${outline_id}/files/pdf`} name="Đề cương .pdf" />
              </span>
            ),
            wide: true,
          },
        ]}
      />
    </Section>
  );
}

function Record({ form }: { form: MinutesForm }) {
  const { progress, title_opinion, content_opinion, conclusion, allow_resubmit } = form.content;
  const text = (value: string | null) => <span className="whitespace-pre-line">{value || "–"}</span>;
  return (
    <>
      <Section title="Tiến trình họp">{text(progress)}</Section>
      <Section title="Kết luận">
        <FactStrip
          items={[
            { label: "Về tên đề tài", value: text(title_opinion), wide: true },
            { label: "Về nội dung", value: text(content_opinion), wide: true },
            { label: "Kết luận", value: <span className="font-medium">{conclusion ?? "–"}</span>, wide: true },
            ...(conclusion === FAILED ? [{ label: "Nộp lại", value: resubmitNote(allow_resubmit), wide: true }] : []),
          ]}
        />
      </Section>
    </>
  );
}

export function FormContent({ form }: { form: FormDetail }) {
  if (isOutline(form)) {
    return <Plan form={form} />;
  }
  if (isMinutes(form)) {
    return (
      <>
        <Meeting form={form} />
        <Record form={form} />
      </>
    );
  }
  return isBallotMinutes(form) ? <BallotContent form={form} /> : null;
}
