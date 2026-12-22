import { ChevronDown, LogOut, UserRound } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useMe, useSession } from "../app/session";

function Avatar({ large }: { large?: boolean }) {
  return (
    <span className={`flex shrink-0 items-center justify-center rounded-full bg-primary-soft text-primary ${large ? "size-11" : "size-[38px]"}`}>
      <UserRound className="size-5" />
    </span>
  );
}

export function AccountMenu() {
  const me = useMe();
  const { logout } = useSession();
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    const close = (event: Event) => {
      if (event instanceof KeyboardEvent ? event.key === "Escape" : !box.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("pointerdown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("pointerdown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);

  return (
    <div ref={box} className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-label="Tài khoản"
        onClick={() => setOpen(!open)}
        className="flex items-center gap-2.5 rounded-item px-2 py-1 text-left hover:bg-[#f1f5f9]"
      >
        <Avatar />
        <span className="hidden leading-snug whitespace-nowrap sm:block">
          <strong className="block font-semibold">{me.name}</strong>
          <span className="block text-sm text-soft">{me.roles.join(", ")}</span>
        </span>
        <ChevronDown className="hidden size-4 text-hint sm:block" />
      </button>
      {open && (
        <div className="absolute top-full right-0 mt-1.5 w-75 rounded-panel bg-white p-1.5 shadow-float">
          <div className="flex items-center gap-3 px-3 pt-3 pb-2.5">
            <Avatar large />
            <div className="min-w-0">
              <strong className="block font-semibold">{me.name}</strong>
              <span className="block truncate text-sm text-soft">{me.email}</span>
            </div>
          </div>
          <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1.5 border-y border-line-soft px-3 py-3 text-[15px]">
            <dt className="text-soft">Vai trò</dt>
            <dd>{me.roles.join(", ")}</dd>
            {me.department && (
              <>
                <dt className="text-soft">Bộ môn</dt>
                <dd className="text-balance">{me.department.name}</dd>
              </>
            )}
          </dl>
          <button
            type="button"
            onClick={() => void logout()}
            className="mt-1.5 flex h-10 w-full items-center gap-2.5 rounded-control px-3 hover:bg-[#f1f5f9]"
          >
            <LogOut className="size-[18px] text-soft" />
            Đăng xuất
          </button>
        </div>
      )}
    </div>
  );
}
