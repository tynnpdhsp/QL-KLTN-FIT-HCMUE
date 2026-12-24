import type { Ballot, BallotForm, Tally } from "../../model/ballot";
import { dateTime, score } from "../../utils/format";
import { FactStrip } from "../FactStrip";
import { FileLink } from "../files";
import { Cell, type Column, Table } from "../Table";
import { Section } from "./FormSheet";

const COLUMNS: Column<Ballot>[] = [
  { title: "Thành viên hội đồng", render: (row) => <Cell title={row.name} note={row.duty} /> },
  {
    title: "Điểm",
    align: "center",
    width: "34%",
    render: (row) => (row.valid ? <span className="font-medium tabular-nums">{score(row.score)}</span> : <span className="text-soft">Không hợp lệ</span>),
  },
];

export function Defence({ form }: { form: BallotForm }) {
  const { thesis_id, meets_at, place, ballots } = form.content;
  const holder = (duty: Ballot["ballot_duty"]) => ballots.find((item) => item.ballot_duty === duty)?.name;
  return (
    <Section title="Buổi bảo vệ">
      <FactStrip
        items={[
          { label: "Thời gian", value: dateTime(meets_at) },
          { label: "Địa điểm", value: place },
          { label: "Trưởng ban kiểm phiếu", value: holder("Trưởng ban") },
          { label: "Thư ký ban kiểm phiếu", value: holder("Thư ký") },
          {
            label: "Khóa luận",
            value: (
              <span className="flex flex-wrap gap-x-5 gap-y-1">
                <FileLink href={`theses/${thesis_id}/files/docx`} name="Khóa luận .docx" />
                <FileLink href={`theses/${thesis_id}/files/pdf`} name="Khóa luận .pdf" />
              </span>
            ),
            wide: true,
          },
        ]}
      />
    </Section>
  );
}

export function TallyStrip({ valid, invalid, average }: Tally) {
  const items = [
    { label: "Phiếu hợp lệ", value: valid },
    { label: "Phiếu không hợp lệ", value: invalid },
    { label: "Điểm trung bình", value: score(average) },
  ];
  return (
    <dl aria-live="polite" className="grid grid-cols-3 divide-x divide-line rounded-control bg-page py-3 text-center">
      {items.map((item) => (
        <div key={item.label} className="flex flex-col justify-between gap-1 px-2">
          <dt className="text-[15px] text-balance text-soft">{item.label}</dt>
          <dd className="text-2xl font-semibold tabular-nums">{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function BallotContent({ form }: { form: BallotForm }) {
  const { ballots, issued, unused, valid_count, invalid_count, average } = form.content;
  return (
    <>
      <Defence form={form} />
      <Section title="Phiếu chấm">
        <div className="-mx-4 -mb-5 border-t border-line-soft sm:-mx-6 sm:[--edge:24px]">
          <Table columns={COLUMNS} rows={ballots} rowKey={(row) => row.member_id} empty="Hội đồng chưa có thành viên" />
        </div>
      </Section>
      <Section title="Kết quả">
        <div className="space-y-5">
          <FactStrip
            items={[
              { label: "Số phiếu đã phát", value: issued?.toString() },
              { label: "Số phiếu không dùng", value: unused?.toString() },
            ]}
          />
          <TallyStrip valid={valid_count} invalid={invalid_count} average={average} />
        </div>
      </Section>
    </>
  );
}
