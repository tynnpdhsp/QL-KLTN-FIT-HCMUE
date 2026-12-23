import { Menu } from "lucide-react";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { longToday } from "../utils/format";
import { AccountMenu } from "./AccountMenu";

export function TopBar({ onMenu }: { onMenu: () => void }) {
  const me = useMe();
  return (
    <header className="sticky top-0 z-10 flex h-17 items-center gap-3 border-b border-line-soft bg-white px-3 sm:px-6">
      <span className="lg:hidden">
        <Button kind="text" icon={<Menu />} aria-label="Mở menu" onClick={onMenu} />
      </span>
      <span className="hidden text-soft sm:inline">{longToday()}</span>
      <span className="flex-1" />
      {me.period && (
        <span className="hidden border-r border-line pr-4 text-soft md:inline">
          Năm học <span className="font-medium text-ink">{me.period.year}</span>
        </span>
      )}
      <AccountMenu />
    </header>
  );
}
