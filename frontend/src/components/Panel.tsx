import type { ReactNode } from "react";

interface Props {
  title?: ReactNode;
  extra?: ReactNode;
  flush?: boolean;
  children: ReactNode;
}

export function Panel({ title, extra, flush, children }: Props) {
  return (
    <section className="overflow-hidden rounded-panel bg-white shadow-panel">
      {(title || extra) && (
        <header className="flex min-h-14 flex-wrap items-center gap-x-4 gap-y-2 border-b border-line-soft px-4 py-3 sm:px-6">
          {title && <h2 className="mr-auto text-[17px] font-semibold">{title}</h2>}
          {extra}
        </header>
      )}
      <div className={flush ? "" : "p-4 sm:p-6"}>{children}</div>
    </section>
  );
}
