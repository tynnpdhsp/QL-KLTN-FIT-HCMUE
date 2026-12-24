import type { ReactNode } from "react";

interface Props {
  title: string;
  note?: string;
  stacked?: boolean;
  children?: ReactNode;
}

const ASIDE =
  "xl:[--photo-end:#0b2a20] xl:[--photo-width:clamp(640px,52vw,860px)] xl:[--photo-right:calc(max(60px,(100vw-1320px)/2)+312px-var(--photo-width)*0.135)]";

export function PageHead({ title, note, stacked, children }: Props) {
  return (
    <header data-full className={`photo photo-strip mb-7 ${children && !stacked ? ASIDE : ""}`}>
      <div
        className={`mx-auto flex min-h-29 w-[min(100%-2*var(--side),1320px)] gap-x-6 gap-y-3.5 ${stacked ? "flex-col py-6" : "flex-wrap items-center py-5"}`}
      >
        <div className={stacked ? "" : "min-w-0 flex-1 basis-80"}>
          <h1 className="text-2xl leading-tight font-bold tracking-[-0.01em] text-balance sm:text-[28px]">{title}</h1>
          {note && <p className="mt-1 text-white/90">{note}</p>}
        </div>
        {children && <div className="flex flex-wrap items-center gap-3 text-ink max-sm:w-full">{children}</div>}
      </div>
    </header>
  );
}
