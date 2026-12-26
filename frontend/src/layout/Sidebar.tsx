import { X } from "lucide-react";
import { Link } from "react-router";
import type { Page } from "../app/routes";
import { Brand } from "../components/Brand";
import { Button } from "../components/Button";
import { Count } from "./Count";
import { type Fit, NARROW_ONLY } from "./fit";

interface Props {
  pages: Page[];
  waiting: Record<string, number>;
  active?: string;
  fit: Fit;
  open: boolean;
  onClose: () => void;
}

export function Sidebar({ pages, waiting, active, fit, open, onClose }: Props) {
  const groups = [...new Set(pages.map((page) => page.group))];
  return (
    <div className={NARROW_ONLY[fit]}>
      {open && <div className="fixed inset-0 z-20 touch-none bg-ink/45" onClick={onClose} aria-hidden="true" />}
      <aside
        className={`fixed inset-y-0 left-0 z-30 flex w-72 max-w-[85vw] flex-col bg-white shadow-float transition-transform ${
          open ? "" : "invisible -translate-x-full"
        }`}
      >
        <div className="flex h-16 shrink-0 items-center justify-between gap-3 border-b border-line-soft pr-2 pl-5">
          <Brand short="always" />
          <Button kind="text" icon={<X />} aria-label="Đóng menu" onClick={onClose} />
        </div>
        <nav className="flex-1 overflow-y-auto overscroll-contain pb-6">
          {groups.map((group) => (
            <div key={group}>
              <p className="px-5 pt-4 pb-1 text-sm text-soft">{group}</p>
              {pages
                .filter((page) => page.group === group)
                .map((page) => (
                  <Link
                    key={page.path}
                    to={page.path}
                    onClick={onClose}
                    aria-current={page.path === active ? "page" : undefined}
                    className={`mx-2.5 flex h-11 items-center gap-3 rounded-item px-2.5 whitespace-nowrap ${
                      page.path === active ? "bg-primary-soft font-semibold text-primary" : "hover:bg-page"
                    }`}
                  >
                    <page.icon className="size-[18px] shrink-0" />
                    <span className="mr-auto">{page.label}</span>
                    <Count value={waiting[page.path]} />
                  </Link>
                ))}
            </div>
          ))}
        </nav>
      </aside>
    </div>
  );
}
