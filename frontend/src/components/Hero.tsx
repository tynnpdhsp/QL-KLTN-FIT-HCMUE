import type { ReactNode } from "react";

export function Hero({ title, note, children }: { title?: string; note?: ReactNode; children?: ReactNode }) {
  return (
    <header data-full className="photo photo-hero">
      <div className="mx-auto min-h-60 w-[min(100%-2*var(--side),1320px)] pt-7 pb-18">
        {title && (
          <h1 className="max-w-190 text-[30px] leading-[1.2] font-bold tracking-[-0.02em] text-balance sm:text-[40px]">{title}</h1>
        )}
        {note && <p className="mt-2 max-w-145">{note}</p>}
        {children && (
          <div className="mt-4 flex flex-wrap gap-3 text-ink max-sm:flex-col [&>a]:min-h-11.5 [&>a]:px-6">{children}</div>
        )}
      </div>
    </header>
  );
}
