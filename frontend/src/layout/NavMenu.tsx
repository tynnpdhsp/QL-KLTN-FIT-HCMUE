import { ChevronDown } from "lucide-react";
import { useRef, useState } from "react";
import { Link } from "react-router";
import type { Page } from "../app/routes";
import { useDismiss } from "../hooks/useDismiss";
import { Count } from "./Count";

interface Props {
  label: string;
  pages: Page[];
  waiting: Record<string, number>;
  active?: string;
}

export function navItem(chosen: boolean): string {
  return `flex items-center gap-2 border-y-3 border-t-transparent text-[15px] whitespace-nowrap focus-visible:-outline-offset-2 ${
    chosen ? "border-b-gold-dark font-semibold text-primary" : "border-b-transparent text-[#3b4a42] hover:text-primary"
  }`;
}

export function NavMenu({ label, pages, waiting, active }: Props) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useDismiss(box, open, () => setOpen(false));

  return (
    <div ref={box} className="relative flex">
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className={navItem(pages.some((page) => page.path === active))}>
        {label}
        <Count value={pages.reduce((sum, page) => sum + (waiting[page.path] ?? 0), 0)} />
        <ChevronDown className="-ml-0.5 size-4" />
      </button>
      {open && (
        <div className="absolute top-full right-0 mt-1.5 w-max min-w-60 rounded-panel bg-white p-1.5 shadow-float">
          {pages.map((page) => (
            <Link
              key={page.path}
              to={page.path}
              onClick={() => setOpen(false)}
              aria-current={page.path === active ? "page" : undefined}
              className={`flex h-10 items-center gap-2.5 rounded-control px-3 ${
                page.path === active ? "bg-primary-soft font-semibold text-primary" : "hover:bg-page"
              }`}
            >
              <page.icon className="size-[18px] shrink-0" />
              <span className="mr-auto whitespace-nowrap">{page.label}</span>
              <Count value={waiting[page.path]} />
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
