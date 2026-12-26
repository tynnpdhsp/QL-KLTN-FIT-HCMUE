import { ChevronRight, Inbox, LoaderCircle } from "lucide-react";
import { type ReactNode, useRef, useState } from "react";
import { Pager } from "./Pager";

export interface Column<T> {
  title: string;
  render: (row: T) => ReactNode;
  align?: "left" | "center";
  width?: string;
}

interface Props<T> {
  columns: Column<T>[];
  rows: T[];
  rowKey?: (row: T) => string | number;
  onOpen?: (row: T) => void;
  canOpen?: (row: T) => boolean;
  empty: string;
  loading?: boolean;
  footer?: ReactNode[];
  plain?: boolean;
  size?: number;
  page?: number;
  onPage?: (page: number) => void;
}

const PAGE_SIZE = 20;

export function Cell({ title, note }: { title: ReactNode; note?: ReactNode }) {
  return (
    <div className="min-w-0">
      <div className="font-medium">{title}</div>
      {note && <div className="mt-0.5 text-[15px] text-soft">{note}</div>}
    </div>
  );
}

function idOf(row: unknown): string | number {
  return (row as { id: string | number }).id;
}

export function Table<T>({
  columns,
  rows,
  rowKey = idOf,
  onOpen,
  canOpen = () => true,
  empty,
  loading,
  footer,
  plain,
  size = PAGE_SIZE,
  page,
  onPage,
}: Props<T>) {
  const [own, setOwn] = useState(1);
  const top = useRef<HTMLDivElement>(null);
  const last = Math.max(1, Math.ceil(rows.length / size));
  const current = Math.min(page ?? own, last);

  function turn(next: number) {
    (onPage ?? setOwn)(next);
    top.current?.scrollIntoView({ block: "nearest" });
  }

  if (rows.length === 0) {
    return (
      <div className="flex min-h-40 flex-col items-center justify-center gap-2.5 p-6 text-center text-soft">
        {loading ? (
          <LoaderCircle className="size-5 animate-spin" aria-label="Đang tải" />
        ) : (
          <>
            <Inbox className="size-8 stroke-[1.4] text-[#9aaaa1]" />
            {empty}
          </>
        )}
      </div>
    );
  }
  return (
    <div>
      <div ref={top} className="scroll-mt-24" />
      <table className={`block w-full sm:table ${plain ? "[--edge:0px]" : ""} ${loading ? "opacity-60" : ""}`}>
        <thead className={plain ? "sr-only" : "hidden bg-page text-soft sm:table-header-group"}>
          <tr>
            {columns.map((column) => (
              <th
                key={column.title}
                scope="col"
                style={{ width: column.width }}
                className={`px-4 py-3 text-[15px] font-semibold text-pretty first:pl-(--edge) last:pr-(--edge) ${column.align === "center" ? "text-center" : "text-left"}`}
              >
                {column.title}
              </th>
            ))}
            {onOpen && <th className="w-10" aria-hidden="true" />}
          </tr>
        </thead>
        <tbody className="block sm:table-row-group">
          {rows.slice((current - 1) * size, current * size).map((row) => {
            const open = onOpen && canOpen(row) ? () => onOpen(row) : undefined;
            return (
              <tr
                key={rowKey(row)}
                tabIndex={open ? 0 : undefined}
                onClick={open}
                onKeyDown={open && ((event) => event.key === "Enter" && event.target === event.currentTarget && open())}
                className={`group block border-b border-line-soft px-(--edge) py-3 sm:table-row sm:p-0 ${
                  open ? "cursor-pointer hover:bg-head focus-visible:-outline-offset-2" : ""
                }`}
              >
                {columns.map((column, index) => (
                  <td
                    key={column.title}
                    className={`flex items-baseline justify-between gap-4 py-1 sm:table-cell sm:px-4 sm:py-3.5 sm:align-middle sm:first:pl-(--edge) sm:last:pr-(--edge) ${
                      column.align === "center" ? "sm:text-center" : ""
                    }`}
                  >
                    {index > 0 && <span className="shrink-0 text-[15px] text-soft sm:hidden">{column.title}</span>}
                    {column.render(row)}
                  </td>
                ))}
                {onOpen && (
                  <td className="hidden pr-4 align-middle sm:table-cell" aria-hidden="true">
                    {open && <ChevronRight className="size-5 text-[#9aaaa1] group-hover:text-primary" />}
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
        {footer && (
          <tfoot className="block bg-head font-semibold sm:table-footer-group">
            <tr className="block px-(--edge) py-3 sm:table-row sm:p-0">
              {columns.map((column, index) => (
                <td
                  key={column.title}
                  className={`flex justify-between gap-4 py-1 sm:table-cell sm:px-4 sm:py-3.5 sm:first:pl-(--edge) sm:last:pr-(--edge) ${
                    column.align === "center" ? "sm:text-center" : ""
                  }`}
                >
                  {index > 0 && <span className="text-[15px] font-normal text-soft sm:hidden">{column.title}</span>}
                  {footer[index]}
                </td>
              ))}
              {onOpen && <td className="hidden sm:table-cell" />}
            </tr>
          </tfoot>
        )}
      </table>
      {last > 1 && <Pager page={current} last={last} size={size} total={rows.length} onChange={turn} />}
    </div>
  );
}
