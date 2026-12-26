import { extensionOf } from "../utils/format";
import type { RoleName } from "./user";

export interface PlannedTask {
  id: number;
  week: string;
  task: string;
  note: string | null;
}

export interface ReportComment {
  lecturer_id: number;
  name: string;
  text: string;
}

export interface ProgressReport {
  id: number;
  sent_on: string;
  work_done: string;
  problems: string | null;
  percent: number | null;
  task_ids: number[];
  files: { id: number; name: string }[];
  comments: ReportComment[];
}

export interface StudentProgress {
  name: string;
  code: string;
  topic: string;
  step: string;
  guides: { role: string; name: string }[];
  outline_id: number | null;
  plan: PlannedTask[];
  reports: ProgressReport[];
  can_comment: boolean;
  max_file_mb: number;
}

export const FILE_KINDS = [".docx", ".pdf", ".pptx", ".xlsx", ".zip", ".png", ".jpg", ".jpeg"];
export const MAX_FILES = 5;
const MAX_TOTAL_MB = 100;
const MB = 1024 * 1024;

export function filesError(files: File[], maxFileMb: number): string | undefined {
  if (files.length > MAX_FILES) {
    return `Mỗi báo cáo đính kèm tối đa ${MAX_FILES} tệp. Hãy bỏ bớt ${files.length - MAX_FILES} tệp.`;
  }
  const strange = files.find((file) => !FILE_KINDS.includes(extensionOf(file.name)));
  if (strange) {
    return `Hệ thống không nhận loại tệp của ${strange.name}. Hãy nén thành tệp .zip rồi đính kèm.`;
  }
  const heavy = files.find((file) => file.size > maxFileMb * MB);
  if (heavy) {
    return `${heavy.name} lớn hơn ${maxFileMb} MB.`;
  }
  const total = files.reduce((sum, file) => sum + file.size, 0);
  return total > MAX_TOTAL_MB * MB ? `Các tệp đính kèm cộng lại không quá ${MAX_TOTAL_MB} MB.` : undefined;
}

export type Scope = "guided" | "department" | "faculty";

export interface FollowedStudent {
  id: number;
  name: string;
  code: string;
  topic: string;
  step: string;
  finished: boolean;
  scopes: Scope[];
  percent: number | null;
  done: number;
  total: number;
  sent_on: string | null;
  commented: boolean;
}

export const SCOPES: { value: Scope; label: string; role: RoleName }[] = [
  { value: "guided", label: "Bạn hướng dẫn", role: "GV" },
  { value: "department", label: "Bộ môn phụ trách", role: "Bộ môn" },
  { value: "faculty", label: "Toàn khoa", role: "BCN Khoa" },
];

export const ORDERS = [
  { value: "stale", label: "Lâu chưa báo cáo trước" },
  { value: "low", label: "Tiến độ thấp trước" },
  { value: "fresh", label: "Báo cáo mới trước" },
] as const;
export type Order = (typeof ORDERS)[number]["value"];

const COMPARE: Record<Order, (a: FollowedStudent, b: FollowedStudent) => number> = {
  stale: (a, b) => (a.sent_on ?? "").localeCompare(b.sent_on ?? ""),
  low: (a, b) => (a.percent ?? -1) - (b.percent ?? -1),
  fresh: (a, b) => (b.sent_on ?? "").localeCompare(a.sent_on ?? ""),
};

export function arrange(students: FollowedStudent[], order: Order): FollowedStudent[] {
  return students.toSorted((a, b) => Number(a.finished) - Number(b.finished) || COMPARE[order](a, b));
}

export function percentOf(done: number, total: number): number | null {
  return total === 0 ? null : Math.floor((200 * done + total) / (2 * total));
}

export function doneText(done: number, total: number): string {
  return `${done} trên ${total} công việc`;
}

export function weekOf(task: PlannedTask): string {
  return /^\d/.test(task.week) ? `Tuần ${task.week}` : task.week;
}
