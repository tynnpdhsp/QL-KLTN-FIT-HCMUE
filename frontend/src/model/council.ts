import { dateTime } from "../utils/format";
import type { FormFile } from "./form";

export const CHAIR = "Chủ tịch";
export const SECRETARY = "Thư ký";
export const MEMBER = "Ủy viên";

export interface Seat {
  lecturer_id: number;
  name: string;
  duty: string;
}

export interface Council {
  id: number;
  number: number;
  meets_at: string | null;
  place: string | null;
  met: boolean;
  members: Seat[];
  outlines: number;
  unscheduled: number;
}

export interface OutlineRow {
  id: number;
  student: string;
  code: string;
  major: string;
  topic: string;
  guides: string[];
  stage: string;
  hearing: number;
  council_id: number | null;
  council: number | null;
  meets_at: string | null;
  place: string | null;
  files: FormFile[];
  assignable: boolean;
  releasable: boolean;
}

export interface CouncilDetail extends Council {
  rows: OutlineRow[];
}

export interface Meeting {
  council: string;
  at: string;
  place: string;
  over: boolean;
  duty: string | null;
  cases: { id: number; student: string; topic: string; guided: boolean }[];
}

const URGENT = ["Chưa có hội đồng", "Chờ lịch họp", "Chờ hội đồng"];

export function byUrgency(a: OutlineRow, b: OutlineRow): number {
  const rank = ({ stage }: OutlineRow) => (URGENT.includes(stage) ? URGENT.indexOf(stage) : URGENT.length);
  return rank(a) - rank(b);
}

export function councilStatus({ meets_at, met, unscheduled }: Council): string {
  if (!meets_at) {
    return "Chờ lịch họp";
  }
  if (!met) {
    return "Sắp họp";
  }
  return unscheduled > 0 ? "Chờ họp lại" : "Đã họp";
}

export function councilLabel({ number, meets_at, met }: Council): string {
  const when = meets_at ? `${met ? "đã họp" : "họp"} ${dateTime(meets_at)}` : "chưa có lịch họp";
  return `Hội đồng ${number}, ${when}`;
}
