export type FormKind = "registration" | "outline" | "outline_minutes" | "ballot_minutes";
export type LevelState = "agreed" | "rejected" | "waiting" | "next";

export interface LevelInfo {
  name: string;
  state: LevelState;
  person: string | null;
  comment: string | null;
  at: string | null;
  signature: string | null;
}

export interface Opinion {
  agree: boolean;
  comment: string;
  signature: string | null;
}

export interface FormFile {
  key: string;
  name: string;
}

export interface WaitingForm {
  id: number;
  name: string;
  student: string;
  topic: string;
  submitted_at: string | null;
  level: string;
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
}

export type RegistrationForm = FormDetail<{
  transcript: boolean;
  deadline: { due_at: string | null; locked: boolean };
}>;

export function isEditable(form: FormDetail): boolean {
  return form.status === "Nháp" || form.status === "Không đồng ý";
}

export function together(values: (string | null | undefined)[]): string {
  return [...new Set(values.filter(Boolean))].join("; ");
}

export function filePath(form: FormDetail, file: FormFile): string {
  return `forms/${form.id}/files/${file.key}`;
}
