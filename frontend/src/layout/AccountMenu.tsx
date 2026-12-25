import { ChevronDown, KeyRound, LogOut, UserRound } from "lucide-react";
import { useRef, useState } from "react";
import { Link } from "react-router";
import { useMe, useSession } from "../app/session";
import { Avatar } from "../components/Avatar";
import { ChangePassword } from "../components/ChangePassword";
import { useDismiss } from "../hooks/useDismiss";

const ITEM = "flex h-10 w-full items-center gap-2.5 rounded-control px-3 hover:bg-page [&>svg]:size-[18px] [&>svg]:text-soft";

export function AccountMenu() {
  const me = useMe();
  const { logout } = useSession();
  const [open, setOpen] = useState(false);
  const [changing, setChanging] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useDismiss(box, open, () => setOpen(false));

  return (
    <div ref={box} className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-label="Tài khoản của bạn"
        title={me.name}
        onClick={() => setOpen(!open)}
        className="-mr-1.5 flex items-center gap-1.5 rounded-item p-1.5 hover:bg-page"
      >
        <Avatar name={me.name} />
        <ChevronDown className="size-4 text-hint" />
      </button>
      {open && (
        <div className="absolute top-full right-0 mt-1.5 w-75 rounded-panel bg-white p-1.5 shadow-float">
          <div className="flex items-center gap-3 px-3 pt-3 pb-2.5">
            <Avatar name={me.name} large />
            <div className="min-w-0">
              <strong className="block font-semibold">{me.name}</strong>
              <span className="block truncate text-sm text-soft">{me.email}</span>
            </div>
          </div>
          <dl className="mb-1.5 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1.5 border-y border-line-soft px-3 py-3 text-[15px]">
            <dt className="text-soft">Vai trò</dt>
            <dd>{me.roles.join(", ")}</dd>
            {me.department && (
              <>
                <dt className="text-soft">Bộ môn</dt>
                <dd className="text-balance">{me.department.name}</dd>
              </>
            )}
          </dl>
          {(me.roles.includes("SV") || me.roles.includes("GV")) && (
            <Link to="/profile" onClick={() => setOpen(false)} className={ITEM}>
              <UserRound />
              Thông tin cá nhân
            </Link>
          )}
          <button
            type="button"
            onClick={() => {
              setOpen(false);
              setChanging(true);
            }}
            className={ITEM}
          >
            <KeyRound />
            Đổi mật khẩu
          </button>
          <button type="button" onClick={() => void logout()} className={ITEM}>
            <LogOut />
            Đăng xuất
          </button>
        </div>
      )}
      {changing && <ChangePassword onClose={() => setChanging(false)} />}
    </div>
  );
}
