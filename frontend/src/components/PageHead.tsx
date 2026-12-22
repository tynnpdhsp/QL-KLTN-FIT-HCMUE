import type { ReactNode } from "react";

export function PageHead({ title, note, children }: { title: string; note?: string; children?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end gap-3">
      <div className="w-full min-w-0 sm:w-auto sm:flex-1">
        <h1 className="text-[26px] leading-tight font-semibold text-balance">{title}</h1>
        {note && <p className="mt-1.5 text-balance text-soft">{note}</p>}
      </div>
      {children && <div className="flex flex-wrap items-center gap-3">{children}</div>}
    </div>
  );
}
