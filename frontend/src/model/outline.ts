import type { FormDetail } from "./form";

export interface PlannedTask {
  week: string;
  task: string;
  note: string | null;
}

export interface OutlineContent {
  weeks: number | null;
  tasks: PlannedTask[];
  docx: boolean;
  pdf: boolean;
  max_file_mb: number;
  deadline: { due_at: string | null; locked: boolean };
  conclusion: Conclusion | null;
  allow_resubmit: boolean | null;
}

export interface MinutesDraft {
  progress: string | null;
  title_opinion: string | null;
  content_opinion: string | null;
  conclusion: Conclusion | null;
  allow_resubmit: boolean | null;
}

export interface MinutesContent extends MinutesDraft {
  outline_id: number;
  meets_at: string | null;
  place: string | null;
  members: { name: string; duty: string }[];
}

export interface AssignedOutline {
  id: number;
  student: string;
  topic: string;
  meets_at: string | null;
  place: string | null;
  minutes: string | null;
}

export type OutlineForm = FormDetail<OutlineContent>;
export type MinutesForm = FormDetail<MinutesContent>;

export const MAX_WEEKS = 52;
export const FAILED = "Không thông qua đề cương";
export const CONCLUSIONS = [
  "Thông qua đề cương",
  "Thông qua đề cương nhưng sinh viên phải chỉnh sửa theo góp ý",
  FAILED,
] as const;
export type Conclusion = (typeof CONCLUSIONS)[number];

export function isOutline(form: FormDetail): form is OutlineForm {
  return form.kind === "outline";
}

export function isMinutes(form: FormDetail): form is MinutesForm {
  return form.kind === "outline_minutes";
}

export function resubmitNote(allowed: boolean | null): string {
  return allowed ? "Cho sửa và nộp lại đề cương" : "Không cho nộp lại đề cương";
}
