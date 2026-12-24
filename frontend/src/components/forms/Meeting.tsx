import type { MinutesForm } from "../../model/outline";
import { dateTime } from "../../utils/format";
import { FactStrip } from "../FactStrip";
import { Section } from "./FormSheet";
import { SourceFiles } from "./SourceFiles";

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
          { label: "Đề cương", value: <SourceFiles name="Đề cương" path={`forms/${outline_id}`} />, wide: true },
        ]}
      />
    </Section>
  );
}
