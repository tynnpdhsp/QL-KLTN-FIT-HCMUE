import type { Deadline } from "../model/user";
import { daysLeft } from "../utils/format";

function DateMark({ value, faded }: { value: string | null; faded: boolean }) {
  const [, month, day] = value?.slice(0, 10).split("-") ?? [];
  return (
    <span className={`flex w-14 shrink-0 flex-col items-center leading-tight whitespace-nowrap tabular-nums ${faded ? "text-hint" : ""}`}>
      <span className="text-xl font-semibold">{day ?? "–"}</span>
      {month && <span className="text-[13px] text-soft">tháng {Number(month)}</span>}
    </span>
  );
}

interface Props {
  deadlines: Deadline[];
  coming?: Deadline;
}

export function DeadlineList({ deadlines, coming }: Props) {
  return (
    <ol className="divide-y divide-line-soft">
      {deadlines.map((item) => (
        <li key={`${item.name} ${item.round}`} className={`flex items-center gap-4 px-4 py-2.5 sm:px-5 ${item === coming ? "bg-primary-soft" : ""}`}>
          <DateMark value={item.due_at} faded={item.locked} />
          <div className={`min-w-0 ${item.locked ? "text-soft" : ""}`}>
            <p className={item === coming ? "font-semibold" : ""}>{item.name}</p>
            <p className="text-[15px] text-soft">
              {item.round && `Đợt báo cáo ${item.round}, `}
              {item.locked ? "đã khóa" : item.due_at ? daysLeft(item.due_at) : "chưa đặt hạn"}
            </p>
          </div>
        </li>
      ))}
    </ol>
  );
}
