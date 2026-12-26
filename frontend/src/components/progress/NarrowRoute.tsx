import { Link } from "react-router";
import type { Step } from "../../model/user";
import { Mark, toneOf } from "./Mark";
import type { Detour, Look, Route } from "./route";

interface Row {
  name: string;
  look: Look;
  crossed: boolean;
  step?: Step;
  aside?: boolean;
}

const DETOURS: Record<Exclude<Detour, "closed">, Row> = {
  open: { name: "Gia hạn sang đợt báo cáo 2", look: "next", crossed: false, aside: true },
  here: { name: "Đợt báo cáo 2", look: "here", crossed: true },
  taken: { name: "Đợt báo cáo 2", look: "done", crossed: true },
};

function rowsOf({ stops, detour, group }: Route): Row[] {
  const shown = stops.filter((stop) => stop.step || stop.group === group);
  if (group !== "Khóa luận" || detour === "closed") {
    return shown;
  }
  return shown.flatMap((stop) => (stop.name === "Khóa luận" ? [stop, DETOURS[detour]] : [stop]));
}

function smallTone(row: Row): string {
  if (row.aside) {
    return "pl-3 text-mark-ink";
  }
  const tones: Record<Look, string> = {
    done: "text-soft",
    next: "text-soft",
    here: "font-semibold text-mark-ink",
    failed: "font-semibold text-danger",
  };
  return tones[row.look];
}

function RowMark({ row }: { row: Row }) {
  if (row.aside) {
    return (
      <svg aria-hidden="true" className="absolute -top-2.5 left-3.5 size-7.5 overflow-visible">
        <path d="M0 0 20 20" fill="none" strokeWidth={3} strokeDasharray="6 6" className="stroke-mark" />
        <circle cx={24} cy={22} r={5} strokeWidth={3} className="fill-white stroke-mark" />
      </svg>
    );
  }
  return (
    <svg aria-hidden="true" viewBox="-14 -14 28 28" className="absolute -top-0.5 left-0 size-7 overflow-visible">
      <Mark look={row.look} big={Boolean(row.step)} />
    </svg>
  );
}

export function NarrowRoute(route: Route) {
  const rows = rowsOf(route);
  return (
    <ol>
      {rows.map((row, index) => (
        <li
          key={row.name}
          aria-current={row.look === "here" || row.look === "failed" ? "step" : undefined}
          className={`relative pl-11 last:pb-0 ${row.step ? "pb-4.5" : "pb-4 text-[15px]"}`}
        >
          {index < rows.length - 1 && (
            <span className={`absolute top-3 -bottom-3 left-[11px] w-1.5 ${rows[index + 1]?.crossed ? "bg-primary" : "bg-[#cbd6d0]"}`} />
          )}
          <RowMark row={row} />
          {row.step ? (
            <Link to={row.step.path} className="group flex items-baseline justify-between gap-3">
              <span className={`font-semibold group-hover:underline ${row.step.state === "next" ? "text-soft" : ""}`}>{row.name}</span>
              <span className={`text-right text-[15px] ${toneOf(row.step, route.failed)}`}>{row.step.status}</span>
            </Link>
          ) : row.aside ? (
            <Link to="/extension" className={`${smallTone(row)} inline-block hover:underline`}>
              {row.name}
            </Link>
          ) : (
            <span className={smallTone(row)}>{row.name}</span>
          )}
        </li>
      ))}
    </ol>
  );
}
