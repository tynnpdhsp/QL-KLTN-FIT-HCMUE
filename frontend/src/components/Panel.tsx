import type { ReactNode } from "react";

interface Props {
  title?: ReactNode;
  extra?: ReactNode;
  flush?: boolean;
  children: ReactNode;
}

export function Panel({ title, extra, flush, children }: Props) {
  return (
    <section className={flush ? "min-w-0" : "min-w-0 rounded-panel border border-line-soft"}>
      {(title || extra) && (
        <header
          className={`flex min-h-13 flex-wrap items-center gap-x-5 gap-y-2 ${flush ? "border-b border-line-soft" : "border-b border-line-soft px-4 py-3 sm:px-6"}`}
        >
          {title && <h2 className="mr-auto font-serif text-xl font-semibold">{title}</h2>}
          {extra}
        </header>
      )}
      <div className={flush ? "" : "p-4 sm:p-6"}>{children}</div>
    </section>
  );
}
