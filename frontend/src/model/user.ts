export type RoleName = "Quản trị" | "SV" | "GV" | "Bộ môn" | "BCN Khoa" | "Thư ký khoa" | "Hỗ trợ kỹ thuật";

export interface Department {
  id: number;
  name: string;
}

export interface Me {
  id: number;
  name: string;
  email: string;
  roles: RoleName[];
  department: Department | null;
  period: { id: number; year: string } | null;
  duties: { outline_member: boolean; outline_secretary: boolean; ballot_secretary: boolean };
  waiting: Record<string, number>;
}

export interface Step {
  name: string;
  status: string;
  state: "done" | "current" | "next";
  path: string;
}

export interface Task {
  title: string;
  note: string;
  action: string;
  path: string;
  due_at: string | null;
}

export interface MyThesis {
  topic: string;
  department: string;
  guides: { role: string; name: string; email: string }[];
}

export interface Bar {
  label: string;
  value: number;
}

export interface GuidedStudent {
  id: number;
  name: string;
  code: string;
  topic: string;
  step: string;
  status: string;
  outline_id: number | null;
}

export interface Deadline {
  name: string;
  round: number | null;
  due_at: string | null;
  locked: boolean;
}

export interface Home {
  cards: { label: string; value: number; note: string; path: string | null }[];
  deadlines: Deadline[];
  round: number | null;
  steps: Step[];
  task: Task | null;
  thesis: MyThesis | null;
  charts: { title: string; unit: string; bars: Bar[] }[];
  students: GuidedStudent[] | null;
}
