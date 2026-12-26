import type { Department } from "./user";

export const CAPABLE = "Xác nhận SV đủ năng lực làm khóa luận.";

export type FormKind =
  | "registration"
  | "topic_change"
  | "extension_request"
  | "outline"
  | "outline_minutes"
  | "outline_review"
  | "ballot_minutes";
export type LevelState = "agreed" | "rejected" | "waiting" | "next";

export interface LevelInfo {
  name: string;
  state: LevelState;
  person: string | null;
  comment: string | null;
  note: string | null;
  at: string | null;
  signature: string | null;
}

export interface Lecturer {
  id: number;
  name: string;
  email: string;
  title: string | null;
  degree: string | null;
  workplace: string | null;
  department: Department | null;
}

export interface Opinion {
  agree: boolean;
  comment: string;
  signature: string | null;
  capable: boolean;
  invited: Lecturer | null;
}

export interface Guiding {
  quota: number | null;
  alone: number;
  shared: number;
  capable: boolean;
  invited: Lecturer | null;
  declined: { name: string; comment: string } | null;
}

export interface FormFile {
  key: string;
  name: string;
}

export interface WaitingForm {
  id: number;
  name: string;
  student: string;
  code: string;
  topic: string;
  submitted_at: string | null;
  level: string;
}

export interface AnsweredForm {
  id: number;
  name: string;
  student: string;
  code: string;
  topic: string;
  result: string;
  person_id: number;
  person: string;
  answered_at: string;
  status: string;
}

export interface SentForm {
  id: number;
  code: string;
  name: string;
  status: string;
  submitted_at: string;
  waiting_since: string | null;
  levels: LevelInfo[];
  page: string;
}

export interface AssignedForm {
  id: number;
  student: string;
  topic: string;
  meets_at: string | null;
  place: string | null;
  minutes: string | null;
}

export interface FormDetail<Content = unknown> {
  id: number | null;
  kind: FormKind;
  code: string;
  title: string;
  status: string;
  created_on: string;
  submitted_at: string | null;
  signature: string | null;
  student: {
    name: string;
    code: string;
    birthday: string | null;
    birthplace: string | null;
    major: string;
    address: string | null;
    phone: string | null;
    email: string;
    course: string | null;
    class_name: string | null;
    program: string | null;
  };
  topic: { id: number; title: string; description: string; department: string };
  supervisors: {
    name: string;
    role: string;
    degree: string | null;
    workplace: string | null;
    address: string | null;
    phone: string | null;
    email: string;
  }[];
  levels: LevelInfo[];
  files: FormFile[];
  content: Content;
  can_approve: boolean;
  can_withdraw: boolean;
}

export type RegistrationForm = FormDetail<{
  transcript: boolean;
  deadline: { due_at: string | null; locked: boolean };
  guiding: Guiding | null;
}>;

export function isRegistration(form: FormDetail): form is RegistrationForm {
  return form.kind === "registration";
}

export function isEditable(form: { status: string }): boolean {
  return form.status === "Nháp" || form.status === "Không đồng ý";
}

export function waitingLevel(form: { levels: LevelInfo[] }): string | undefined {
  return form.levels.find((level) => level.state === "waiting")?.name;
}

export function subjectOf(form: FormDetail): string {
  return `${form.title}, SV ${form.student.name}`;
}

export function rankOf({ title, degree }: Lecturer): string {
  return [title, degree].filter(Boolean).join(", ");
}

export function overloadOf({ quota, alone, shared }: Guiding, paired: boolean): string | undefined {
  const count = paired ? shared : alone;
  if (quota === null || count <= quota) {
    return undefined;
  }
  const students = (value: number) => `${value.toLocaleString("vi-VN")}\u00a0SV`;
  const half = paired ? " SV có hai GVHD được tính là nửa SV." : "";
  return `Nhận thêm SV này thì bạn hướng dẫn ${students(count)}, vượt mức tối đa ${students(quota)}.${half} Bạn vẫn đồng\u00a0ý\u00a0được.`;
}

export function remarksOf(...parts: (string | null | undefined | false)[]): string {
  return parts.filter(Boolean).join("\n");
}

export function together(values: (string | null | undefined)[]): string {
  return [...new Set(values.filter(Boolean))].join("; ");
}

export function filePath(form: FormDetail, file: FormFile): string {
  return `forms/${form.id}/files/${file.key}`;
}
