import type { Ballot, BallotForm, Tally } from "../../model/ballot";
import { dateTime, score } from "../../utils/format";
import { FactStrip } from "../FactStrip";
import { Section } from "./FormSheet";
import { SourceFiles } from "./SourceFiles";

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
          { label: "Khóa luận", value: <SourceFiles name="Khóa luận" path={`theses/${thesis_id}`} />, wide: true },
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
