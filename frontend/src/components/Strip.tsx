import type { ReactNode } from "react";

type Tone = "info" | "ok" | "warn" | "error";

const TONES: Record<Tone, string> = {
  info: "border-[#bcd5e8] bg-[#f1f7fc]",
  ok: "border-[#b7d9c7] bg-[#eef7f1]",
  warn: "border-[#ead196] bg-[#fdf7e5]",
  error: "border-[#ecbcb6] bg-[#fdf1ef]",
};

export function Strip({ tone = "info", children }: { tone?: Tone; children: ReactNode }) {
  return <div className={`rounded-control border px-4 py-2.5 leading-relaxed ${TONES[tone]}`}>{children}</div>;
}
