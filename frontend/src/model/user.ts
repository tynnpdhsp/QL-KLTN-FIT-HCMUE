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
  duties: { outline_secretary: boolean; ballot_secretary: boolean };
}

export interface Home {
  cards: { label: string; value: number; path: string | null }[];
  deadlines: { name: string; round: number | null; due_at: string | null; locked: boolean }[];
  steps: { name: string; status: string; path: string }[];
}
