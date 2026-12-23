import { ChevronRight, Inbox, LoaderCircle } from "lucide-react";
import type { ReactNode } from "react";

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
  empty: string;
  loading?: boolean;
  footer?: ReactNode[];
}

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

export function Table<T>({ columns, rows, rowKey = idOf, onOpen, empty, loading, footer }: Props<T>) {
  if (rows.length === 0) {
    return (
      <div className="flex min-h-40 flex-col items-center justify-center gap-2.5 p-6 text-center text-soft">
        {loading ? (
          <LoaderCircle className="size-5 animate-spin" aria-label="Đang tải" />
        ) : (
          <>
            <Inbox className="size-8 stroke-[1.4] text-[#94a3b8]" />
            {empty}
          </>
        )}
      </div>
    );
  }
  return (
    <table className={`block w-full sm:table ${loading ? "opacity-60" : ""}`}>
      <thead className="hidden bg-head text-soft sm:table-header-group">
        <tr>
          {columns.map((column) => (
            <th
              key={column.title}
              scope="col"
              style={{ width: column.width }}
              className={`px-4 py-3 font-semibold text-pretty first:pl-6 last:pr-6 ${column.align === "center" ? "text-center" : "text-left"}`}
            >
              {column.title}
            </th>
          ))}
          {onOpen && <th className="w-10" aria-hidden="true" />}
        </tr>
      </thead>
      <tbody className="block sm:table-row-group">
        {rows.map((row) => (
          <tr
            key={rowKey(row)}
            tabIndex={onOpen ? 0 : undefined}
            onClick={onOpen && (() => onOpen(row))}
            onKeyDown={onOpen && ((event) => event.key === "Enter" && event.target === event.currentTarget && onOpen(row))}
            className={`group block border-t border-line-soft px-4 py-3 first:border-t-0 sm:table-row sm:p-0 sm:first:border-t ${
              onOpen ? "cursor-pointer hover:bg-head focus-visible:-outline-offset-2" : ""
            }`}
          >
            {columns.map((column, index) => (
              <td
                key={column.title}
                className={`flex items-baseline justify-between gap-4 py-1 sm:table-cell sm:px-4 sm:py-3.5 sm:align-middle sm:first:pl-6 sm:last:pr-6 ${
                  column.align === "center" ? "sm:text-center" : ""
                }`}
              >
                {index > 0 && <span className="shrink-0 text-[15px] text-soft sm:hidden">{column.title}</span>}
                {column.render(row)}
              </td>
            ))}
            {onOpen && (
              <td className="hidden pr-4 align-middle sm:table-cell" aria-hidden="true">
                <ChevronRight className="size-5 text-[#cbd5e1] group-hover:text-primary" />
              </td>
            )}
          </tr>
        ))}
      </tbody>
      {footer && (
        <tfoot className="block border-t border-line bg-head font-semibold sm:table-footer-group">
          <tr className="block px-4 py-3 sm:table-row sm:p-0">
            {columns.map((column, index) => (
              <td
                key={column.title}
                className={`flex justify-between gap-4 py-1 sm:table-cell sm:px-4 sm:py-3 sm:first:pl-6 sm:last:pr-6 ${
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
  );
}
