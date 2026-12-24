import { Menu } from "lucide-react";
import { Link } from "react-router";
import type { Page } from "../app/routes";
import { Brand } from "../components/Brand";
import { Button } from "../components/Button";
import { AccountMenu } from "./AccountMenu";
import { Count } from "./Count";

interface Props {
  pages: Page[];
  waiting: Record<string, number>;
  active?: string;
  crowded: boolean;
  onMenu: () => void;
}

export function TopBar({ pages, waiting, active, crowded, onMenu }: Props) {
  return (
    <header className="sticky top-0 z-10 flex h-16 items-center border-b border-line-soft bg-white px-[max(var(--side),(100%-1320px)/2)] xl:h-19.5 xl:gap-6">
      <span className={`-ml-3 ${crowded ? "min-[85rem]:hidden" : "xl:hidden"}`}>
        <Button kind="text" icon={<Menu />} aria-label="Mở menu" onClick={onMenu} />
      </span>
      <Link to="/" className="mr-auto min-w-0 rounded-item">
        <Brand short="phone" school={crowded ? "hidden sm:block min-[85rem]:hidden" : "hidden sm:block xl:hidden min-[85rem]:block"} />
      </Link>
      <nav aria-label="Menu" className={`hidden h-full items-stretch gap-5 min-[90rem]:gap-7 ${crowded ? "min-[85rem]:flex" : "xl:flex"}`}>
        {pages.map((page) => (
          <Link
            key={page.path}
            to={page.path}
            aria-current={page.path === active ? "page" : undefined}
            className={`flex items-center gap-2 border-y-3 border-t-transparent text-[15px] whitespace-nowrap focus-visible:-outline-offset-2 ${
              page.path === active ? "border-b-gold-dark font-semibold text-primary" : "border-b-transparent text-[#3b4a42] hover:text-primary"
            }`}
          >
            {page.label}
            <Count value={waiting[page.path]} />
          </Link>
        ))}
      </nav>
      <AccountMenu />
    </header>
  );
}
