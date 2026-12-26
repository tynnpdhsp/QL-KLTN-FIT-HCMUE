import { ChevronLeft, ChevronRight } from "lucide-react";
import { Fragment } from "react";

interface Props {
  page: number;
  last: number;
  size: number;
  total: number;
  unit?: string;
  onChange: (page: number) => void;
}

const LOOK = "flex h-9 min-w-9 items-center justify-center rounded-control px-2 tabular-nums";
const PLAIN = "hover:bg-page disabled:pointer-events-none disabled:opacity-40";

function listPages(page: number, last: number): number[] {
  const middle = Math.max(4, Math.min(page, last - 3));
  const near = (number: number) => number === 1 || number === last || Math.abs(number - middle) <= 1;
  const all = Array.from({ length: last }, (_, index) => index + 1);
  return all.filter((number) => near(number) || (near(number - 1) && near(number + 1)));
}

export function Pager({ page, last, size, total, unit = "Dòng", onChange }: Props) {
  const pages = listPages(page, last);
  return (
    <nav aria-label="Phân trang" className="flex flex-wrap items-center justify-between gap-x-5 gap-y-2 py-4">
      <p className="text-soft tabular-nums">
        {unit} {(page - 1) * size + 1} – {Math.min(page * size, total)} trong {total}
      </p>
      <div className="flex items-center gap-1">
        <button type="button" aria-label="Trang trước" disabled={page === 1} onClick={() => onChange(page - 1)} className={`${LOOK} ${PLAIN}`}>
          <ChevronLeft className="size-[18px]" />
        </button>
        <span className="px-1 tabular-nums sm:hidden">
          {page}/{last}
        </span>
        {pages.map((number, index) => (
          <Fragment key={number}>
            {number - (pages[index - 1] ?? 0) > 1 && <span className={`${LOOK} text-soft max-sm:hidden`}>…</span>}
            <button
              type="button"
              aria-label={`Trang ${number}`}
              aria-current={number === page ? "page" : undefined}
              onClick={() => onChange(number)}
              className={`${LOOK} max-sm:hidden ${number === page ? "bg-primary font-semibold text-white" : PLAIN}`}
            >
              {number}
            </button>
          </Fragment>
        ))}
        <button type="button" aria-label="Trang sau" disabled={page === last} onClick={() => onChange(page + 1)} className={`${LOOK} ${PLAIN}`}>
          <ChevronRight className="size-[18px]" />
        </button>
      </div>
    </nav>
  );
}
