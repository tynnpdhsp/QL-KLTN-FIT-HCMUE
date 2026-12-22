export type FormKind = "registration" | "outline" | "outline_minutes" | "ballot_minutes";
export type LevelState = "agreed" | "rejected" | "waiting" | "next";

export interface LevelInfo {
  name: string;
  state: LevelState;
  person: string | null;
  comment: string | null;
  at: string | null;
}

export interface FormFile {
  key: string;
  name: string;
}

export interface FormDetail<Content = unknown> {
  id: number;
  kind: FormKind;
  code: string;
  title: string;
  status: string;
  created_on: string;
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
    phone: string | null;
    email: string;
  }[];
  levels: LevelInfo[];
  files: FormFile[];
  content: Content;
  can_approve: boolean;
}
