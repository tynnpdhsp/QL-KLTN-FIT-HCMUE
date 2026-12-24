import { type ReactNode, useState } from "react";
import type { Page } from "../app/routes";
import { useMe } from "../app/session";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

const ROOMY = 5;

export function AppLayout({ pages, active, children }: { pages: Page[]; active?: string; children: ReactNode }) {
  const me = useMe();
  const [open, setOpen] = useState(false);
  const crowded = pages.length > ROOMY;
  return (
    <>
      <TopBar pages={pages} waiting={me.waiting} active={active} crowded={crowded} onMenu={() => setOpen(true)} />
      <Sidebar pages={pages} waiting={me.waiting} active={active} crowded={crowded} open={open} onClose={() => setOpen(false)} />
      <main className="page">{children}</main>
    </>
  );
}
