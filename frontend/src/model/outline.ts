import type { FormDetail } from "./form";

export interface PlannedTask {
  week: string;
  task: string;
  note: string | null;
}

export interface Review {
  id: number;
  name: string;
  duty: string;
  conclusion: Conclusion;
}

export interface Hearing {
  number: number;
  over: boolean;
  meets_at: string | null;
  place: string | null;
  minutes: { id: number; status: string; conclusion: Conclusion | null; allow_resubmit: boolean | null } | null;
  reviews: Review[];
  missing: { name: string; duty: string }[];
}

export interface Revision {
  again: boolean;
  sent: boolean;
  refusal: string | null;
  deadline: { due_at: string | null; locked: boolean };
}

interface Heard {
  hearing: number;
  hearings: Hearing[];
  meets_at: string | null;
  place: string | null;
}

export interface OutlineContent extends Heard {
  weeks: number | null;
  tasks: PlannedTask[];
  docx: boolean;
  pdf: boolean;
  max_file_mb: number;
  deadline: { due_at: string | null; locked: boolean };
  conclusion: Conclusion | null;
  allow_resubmit: boolean | null;
  revision: Revision | null;
}

export interface MinutesDraft {
  progress: string | null;
  title_opinion: string | null;
  content_opinion: string | null;
  conclusion: Conclusion | null;
  allow_resubmit: boolean | null;
}

export interface MinutesContent extends MinutesDraft, Heard {
  outline_id: number;
  members: { name: string; duty: string }[];
}

export interface ReviewContent extends Heard {
  outline_id: number;
  open: boolean;
  reviewer: { name: string; workplace: string | null };
  remarks: string[];
  other: string | null;
  title_opinion: string | null;
  conclusion: Conclusion | null;
}

export interface ReviewRow {
  id: number;
  student: string;
  topic: string;
  hearing: number;
  meets_at: string | null;
  place: string | null;
  stage: string;
  review: string | null;
}

export type OutlineForm = FormDetail<OutlineContent>;
export type MinutesForm = FormDetail<MinutesContent>;
export type ReviewForm = FormDetail<ReviewContent>;

export const MAX_WEEKS = 52;
export const PASSED = "Thông qua đề cương";
export const CHANGES = "Thông qua đề cương nhưng sinh viên phải chỉnh sửa theo góp ý";
export const FAILED = "Không thông qua đề cương";
export const CONCLUSIONS = [PASSED, CHANGES, FAILED] as const;
export type Conclusion = (typeof CONCLUSIONS)[number];

export const CRITERIA = [
  "Tên đề tài phù hợp với ngành đào tạo và không trùng lặp tên đề tài",
  "Tính cấp thiết của đề tài về lí luận và thực tiễn",
  "Mức độ rõ ràng của mục tiêu, nhiệm vụ nghiên cứu, khách thể, đối tượng nghiên cứu, giả thuyết khoa học, phạm vi nghiên cứu",
  "Tính phù hợp của các phương pháp nghiên cứu dự kiến",
  "Về mức độ nghiên cứu tổng quan các vấn đề liên quan đến nội dung đề tài",
  "Cấu trúc nội dung đề cương chi tiết của khoá luận đầy đủ, phù hợp tên đề tài",
  "Nguồn tài liệu phục vụ nghiên cứu và phù hợp với đề tài",
  "Dự kiến tiến độ thực hiện khoá luận",
];

export function isOutline(form: FormDetail): form is OutlineForm {
  return form.kind === "outline";
}

export function isMinutes(form: FormDetail): form is MinutesForm {
  return form.kind === "outline_minutes";
}

export function isReview(form: FormDetail): form is ReviewForm {
  return form.kind === "outline_review";
}

const SOURCES: Record<string, string> = {
  docx: "Đề cương .docx",
  pdf: "Đề cương .pdf",
  revised_docx: "Bản đã chỉnh sửa .docx",
  revised_pdf: "Bản đã chỉnh sửa .pdf",
  completed: "Mẫu 2.1 đã ký",
};

export function sourceLabel(key: string): string {
  const [, hearing, kind] = /^hearing_(\d+)_(docx|pdf)$/.exec(key) ?? [];
  return hearing ? `Bản xét lần ${hearing} .${kind}` : (SOURCES[key] ?? key);
}

export function hearingsOf(form: FormDetail): Hearing[] {
  return isOutline(form) || isMinutes(form) || isReview(form) ? form.content.hearings : [];
}

export function stageOf(conclusion: Conclusion): string {
  return { [PASSED]: "Thông qua", [CHANGES]: "Phải chỉnh sửa", [FAILED]: "Không thông qua" }[conclusion];
}

export function resubmitNote(allowed: boolean | null): string {
  return allowed ? "Cho sửa và nộp lại đề cương" : "Không cho nộp lại đề cương";
}
