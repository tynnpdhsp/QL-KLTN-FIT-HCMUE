import { type ReactNode, useState } from "react";
import type { Page } from "../app/routes";
import { useMe } from "../app/session";
import { fitOf } from "./fit";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

export function AppLayout({ pages, active, children }: { pages: Page[]; active?: string; children: ReactNode }) {
  const me = useMe();
  const [open, setOpen] = useState(false);
  const fit = fitOf(pages);
  return (
    <>
      <TopBar pages={pages} waiting={me.waiting} active={active} fit={fit} onMenu={() => setOpen(true)} />
      <Sidebar pages={pages} waiting={me.waiting} active={active} fit={fit} open={open} onClose={() => setOpen(false)} />
      <main className="page">{children}</main>
    </>
  );
}
