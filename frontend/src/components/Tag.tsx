import type { ReactNode } from "react";
import { colorOf, type TagColor } from "../model/status";

const COLORS: Record<TagColor, string> = {
  green: "bg-[#dff1e7] text-[#0b5a42]",
  gold: "bg-[#fdf0cd] text-[#7a5200]",
  red: "bg-[#fbe3e0] text-[#8f1d15]",
  blue: "bg-[#dcebf7] text-[#0b4a78]",
  gray: "bg-[#edf1ee] text-[#55645c]",
};

export function Tag({ color = "gray", children }: { color?: TagColor; children: ReactNode }) {
  return (
    <span className={`inline-block rounded-[4px] px-2.5 py-0.5 text-sm font-medium sm:whitespace-nowrap ${COLORS[color]}`}>
      {children}
    </span>
  );
}

export function StatusTag({ status }: { status: string }) {
  return <Tag color={colorOf(status)}>{status}</Tag>;
}
