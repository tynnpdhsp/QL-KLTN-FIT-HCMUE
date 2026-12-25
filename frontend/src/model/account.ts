import type { Department, RoleName } from "./user";

export const ROLES: RoleName[] = ["Quản trị", "SV", "GV", "Bộ môn", "BCN Khoa", "Thư ký khoa", "Hỗ trợ kỹ thuật"];
export const TITLES = ["Phó giáo sư", "Giáo sư"];
export const DEGREES = ["Thạc sĩ", "Tiến sĩ"];
export const MIN_PASSWORD = 8;

export type RosterKind = "student" | "lecturer";

export interface Category {
  id: number;
  name: string;
}

export interface Study {
  code: string;
  major: Category;
  course: string;
  class_name: string;
  program: string;
}

export interface Work {
  title: string | null;
  degree: string | null;
  workplace: string | null;
  department: Department | null;
}

export interface Account {
  id: number;
  name: string;
  email: string;
  phone: string | null;
  roles: RoleName[];
  locked: boolean;
  activated: boolean;
  student: Study | null;
  lecturer: Work | null;
}

export interface Profile extends Account {
  address: string | null;
  birthday: string | null;
  birthplace: string | null;
}

export interface Report {
  added: number;
  failed: { row: number; person: string; reason: string }[];
}

export interface EnrolledStudent {
  id: number;
  name: string;
  code: string;
  email: string;
  major: string;
  class_name: string;
  registration: string | null;
  registered: boolean;
}

export function accountStatus({ locked, activated }: Account): string {
  if (locked) {
    return "Đã khóa";
  }
  return activated ? "Hoạt động" : "Chưa đặt mật khẩu";
}

export function emailError(email: string): string | undefined {
  if (!email.trim()) {
    return "Hãy nhập email.";
  }
  return /^[\w.%+-]+@[\w-]+(\.[\w-]+)+$/.test(email.trim()) ? undefined : "Email không hợp lệ.";
}

export function needed(text: string, label: string): string | undefined {
  return text.trim() ? undefined : `Hãy nhập ${label}.`;
}
