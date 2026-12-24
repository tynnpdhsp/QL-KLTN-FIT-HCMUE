import type { Deadline } from "../model/user";
import { date, daysLeft } from "../utils/format";

interface Props {
  deadlines: Deadline[];
  coming?: Deadline;
}

function remaining({ due_at, locked }: Deadline): string {
  if (locked) {
    return "đã khóa";
  }
  return due_at ? daysLeft(due_at) : "chưa đặt hạn";
}

export function DeadlineList({ deadlines, coming }: Props) {
  return (
    <ol className="divide-y divide-line-soft">
      {deadlines.map((item) => (
        <li
          key={`${item.name} ${item.round}`}
          className={`grid grid-cols-[6.5rem_1fr] gap-x-3 py-2.5 sm:grid-cols-[6.5rem_1fr_auto] ${item.locked ? "text-soft" : ""}`}
        >
          <span className={`tabular-nums ${item === coming ? "font-semibold" : ""}`}>{date(item.due_at) || "–"}</span>
          <span className="min-w-0">
            <span className={item === coming ? "font-semibold" : ""}>{item.name}</span>
            {item.round && (
              <>
                , <span className="whitespace-nowrap text-soft">đợt báo cáo {item.round}</span>
              </>
            )}
          </span>
          <span className="whitespace-nowrap text-soft max-sm:col-start-2">{remaining(item)}</span>
        </li>
      ))}
    </ol>
  );
}
