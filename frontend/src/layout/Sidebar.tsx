import { X } from "lucide-react";
import { Link } from "react-router";
import type { Page } from "../app/routes";
import { Button } from "../components/Button";

interface Props {
  pages: Page[];
  waiting: Record<string, number>;
  active?: string;
  open: boolean;
  onClose: () => void;
}

export function Sidebar({ pages, waiting, active, open, onClose }: Props) {
  const groups = [...new Set(pages.map((page) => page.group))];
  return (
    <>
      {open && <div className="fixed inset-0 z-20 bg-ink/35 lg:hidden" onClick={onClose} aria-hidden="true" />}
      <aside
        className={`fixed inset-y-0 left-0 z-30 flex w-62 flex-col border-r border-line-soft bg-white transition-transform lg:visible lg:translate-x-0 ${
          open ? "" : "invisible -translate-x-full"
        }`}
      >
        <div className="flex h-17 shrink-0 items-center gap-3 px-5">
          <img src="/logo.png" alt="" className="h-9" />
          <strong className="flex-1 text-[19px] font-semibold whitespace-nowrap">Khóa luận FIT</strong>
          <span className="lg:hidden">
            <Button kind="text" icon={<X />} aria-label="Đóng menu" onClick={onClose} />
          </span>
        </div>
        <nav className="flex-1 overflow-y-auto pb-6">
          {groups.map((group) => (
            <div key={group}>
              <p className="px-4 pt-3 pb-1.5 text-sm text-hint">{group}</p>
              {pages
                .filter((page) => page.group === group)
                .map((page) => (
                  <Link
                    key={page.path}
                    to={page.path}
                    onClick={onClose}
                    aria-current={page.path === active ? "page" : undefined}
                    className={`mx-3 my-1 flex h-11 items-center gap-2.5 rounded-item px-4 whitespace-nowrap ${
                      page.path === active ? "bg-primary-soft text-primary" : "text-[#334155] hover:bg-[#f1f5f9]"
                    }`}
                  >
                    <page.icon className="size-[18px] shrink-0" />
                    {page.label}
                    {waiting[page.path] && (
                      <span className="ml-auto min-w-6 rounded-full bg-danger px-1.5 text-center text-[13px] leading-6 text-white tabular-nums">
                        {waiting[page.path]}
                      </span>
                    )}
                  </Link>
                ))}
            </div>
          ))}
        </nav>
      </aside>
    </>
  );
}
