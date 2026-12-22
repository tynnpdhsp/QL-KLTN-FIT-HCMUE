import { type ReactNode, useState } from "react";
import type { Page } from "../app/routes";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

export function AppLayout({ pages, active, children }: { pages: Page[]; active?: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="lg:pl-62">
      <Sidebar pages={pages} active={active} open={open} onClose={() => setOpen(false)} />
      <TopBar onMenu={() => setOpen(true)} />
      <main className="mx-auto max-w-[1440px] p-4 sm:p-6">{children}</main>
    </div>
  );
}
