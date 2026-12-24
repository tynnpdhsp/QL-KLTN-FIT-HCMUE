import type { ReactNode } from "react";

export function PageHead({ title, note, children }: { title: string; note?: string; children?: ReactNode }) {
  return (
    <header data-full className="photo mb-7">
      <div className="mx-auto flex min-h-29 w-[min(100%-2*var(--side),1320px)] flex-wrap items-center gap-x-6 gap-y-3.5 py-5">
        <div className="min-w-0 flex-1 basis-80">
          <h1 className="font-serif text-[27px] leading-tight font-semibold text-balance sm:text-3xl">{title}</h1>
          {note && <p className="mt-1 text-white/90">{note}</p>}
        </div>
        {children && <div className="flex flex-wrap items-center gap-3 text-ink max-sm:w-full">{children}</div>}
      </div>
    </header>
  );
}
