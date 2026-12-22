import type { ReactNode } from "react";

type Tone = "info" | "ok" | "warn" | "error";

const TONES: Record<Tone, string> = {
  info: "border-l-[#2563eb] bg-[#eff6ff]",
  ok: "border-l-[#16a34a] bg-[#f0fdf4]",
  warn: "border-l-[#d97706] bg-[#fffbeb]",
  error: "border-l-[#dc2626] bg-[#fef2f2]",
};

export function Strip({ tone = "info", children }: { tone?: Tone; children: ReactNode }) {
  return <div className={`rounded-r-control border-l-4 px-3.5 py-2.5 leading-relaxed ${TONES[tone]}`}>{children}</div>;
}
