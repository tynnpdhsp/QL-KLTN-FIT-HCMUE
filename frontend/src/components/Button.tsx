import { LoaderCircle } from "lucide-react";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Link } from "react-router";

type Kind = "primary" | "default" | "danger" | "text";

interface Props extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "type"> {
  kind?: Kind;
  icon?: ReactNode;
  loading?: boolean;
  submit?: boolean;
  to?: string;
  state?: unknown;
}

const KINDS: Record<Kind, string> = {
  primary: "border-(--button) bg-(--button) font-semibold text-(--button-ink) hover:border-(--button-hover) hover:bg-(--button-hover)",
  default: "border-line bg-white text-ink hover:border-primary hover:text-primary",
  danger: "border-danger bg-danger font-semibold text-white hover:border-danger-dark hover:bg-danger-dark",
  text: "border-transparent text-soft hover:bg-page hover:text-ink",
};
const BASE =
  "inline-flex min-h-10.5 items-center justify-center gap-2 rounded-control border px-4.5 py-1.5 whitespace-nowrap transition-colors disabled:pointer-events-none disabled:opacity-55 [&>svg]:size-[18px] [&>svg]:shrink-0";

export function Button({ kind = "default", icon, loading, submit, to, state, children, ...rest }: Props) {
  const className = `${BASE} ${KINDS[kind]} ${children ? "" : "px-2.5"}`;
  if (to) {
    return (
      <Link to={to} state={state} className={className}>
        {icon}
        {children}
      </Link>
    );
  }
  return (
    <button {...rest} type={submit ? "submit" : "button"} disabled={rest.disabled || loading} className={className}>
      {loading ? <LoaderCircle className="animate-spin" /> : icon}
      {children}
    </button>
  );
}
