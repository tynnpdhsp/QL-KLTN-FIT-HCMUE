import type { ReactNode } from "react";
import { colorOf, type TagColor } from "../model/status";

const COLORS: Record<TagColor, string> = {
  green: "bg-[#d9f7be] text-[#237804]",
  gold: "bg-[#fff1b8] text-[#874d00]",
  red: "bg-[#ffccc7] text-[#a8071a]",
  blue: "bg-[#bae0ff] text-[#003eb3]",
  gray: "bg-[#e2e8f0] text-[#334155]",
};

export function Tag({ color = "gray", children }: { color?: TagColor; children: ReactNode }) {
  return (
    <span className={`inline-block rounded-[4px] px-2 py-0.5 text-sm whitespace-nowrap ${COLORS[color]}`}>
      {children}
    </span>
  );
}

export function StatusTag({ status }: { status: string }) {
  return <Tag color={colorOf(status)}>{status}</Tag>;
}
