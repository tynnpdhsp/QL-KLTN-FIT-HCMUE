import { Menu } from "lucide-react";
import { Link } from "react-router";
import type { Page } from "../app/routes";
import { Brand } from "../components/Brand";
import { Button } from "../components/Button";
import { AccountMenu } from "./AccountMenu";
import { Count } from "./Count";
import { type Fit, FOLDED, NARROW_ONLY, SCHOOL, WIDE_ONLY } from "./fit";
import { navItem, NavMenu } from "./NavMenu";

interface Props {
  pages: Page[];
  waiting: Record<string, number>;
  active?: string;
  fit: Fit;
  onMenu: () => void;
}

export function TopBar({ pages, waiting, active, fit, onMenu }: Props) {
  const folded = pages.filter((page) => page.group === FOLDED);
  return (
    <header className="sticky top-0 z-10 flex h-16 items-center border-b border-line-soft bg-white px-[max(var(--side),(100%-1320px)/2)] xl:h-19.5 xl:gap-6">
      <span className={`-ml-3 ${NARROW_ONLY[fit]}`}>
        <Button kind="text" icon={<Menu />} aria-label="Mở menu" onClick={onMenu} />
      </span>
      <Link to="/" className="mr-auto min-w-0 rounded-item">
        <Brand short="phone" school={SCHOOL[fit]} />
      </Link>
      <nav aria-label="Menu" className={`hidden h-full items-stretch gap-5 min-[90rem]:gap-7 ${WIDE_ONLY[fit]}`}>
        {pages
          .filter((page) => page.group !== FOLDED)
          .map((page) => (
            <Link key={page.path} to={page.path} aria-current={page.path === active ? "page" : undefined} className={navItem(page.path === active)}>
              {page.label}
              <Count value={waiting[page.path]} />
            </Link>
          ))}
        {folded.length > 0 && <NavMenu label={FOLDED} pages={folded} active={active} />}
      </nav>
      <AccountMenu />
    </header>
  );
}
