import { Menu } from "lucide-react";
import { Link } from "react-router";
import type { Page } from "../app/routes";
import { Button } from "../components/Button";
import { AccountMenu } from "./AccountMenu";
import { Count } from "./Count";

const ROOMY = 5;

interface Props {
  pages: Page[];
  waiting: Record<string, number>;
  active?: string;
  onMenu: () => void;
}

export function TopBar({ pages, waiting, active, onMenu }: Props) {
  return (
    <header className="sticky top-0 z-10 flex h-16 items-center border-b border-line-soft bg-white px-(--side) xl:h-19.5 xl:gap-6">
      <span className="-ml-3 xl:hidden">
        <Button kind="text" icon={<Menu />} aria-label="Mở menu" onClick={onMenu} />
      </span>
      <Link to="/" className="mr-auto flex min-w-0 items-center gap-3.5 rounded-item leading-snug">
        <img src="/logo.png" alt="" className="h-9 xl:h-11.5" />
        <strong className={`font-semibold whitespace-nowrap ${pages.length > ROOMY ? "" : "sm:hidden"}`}>Khóa luận FIT</strong>
        {pages.length <= ROOMY && (
          <span className="hidden min-w-0 sm:block">
            <strong className="block truncate font-semibold">Khoa Công nghệ Thông tin</strong>
            <span className="block truncate text-sm text-soft xl:hidden min-[85rem]:block">Trường Đại học Sư phạm Thành phố Hồ Chí Minh</span>
          </span>
        )}
      </Link>
      <nav aria-label="Menu" className="hidden h-full items-stretch gap-7 xl:flex">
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
