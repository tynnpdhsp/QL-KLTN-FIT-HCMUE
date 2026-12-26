export type ScanStatus = "Chưa quét" | "Đạt" | "Chưa đạt";

export interface Scan {
  percent: number;
  result: "Đạt" | "Chưa đạt";
}

export interface MyThesis {
  id: number;
  submitted_at: string;
  has_council: boolean;
  scan: Scan | null;
}

export interface ThesisState {
  round: number | null;
  deadline: { due_at: string | null; locked: boolean } | null;
  max_file_mb: number;
  thesis: MyThesis | null;
  earlier: MyThesis[];
}

export interface ThesisRow extends MyThesis {
  student: { code: string; name: string };
  topic: string;
  outdated: boolean;
}

export const MAX_DUPLICATE = 20;

export function scanStatus(thesis: MyThesis): ScanStatus {
  return thesis.scan?.result ?? "Chưa quét";
}

export function filePath(thesis: MyThesis, kind: "docx" | "pdf" | "scan"): string {
  return `theses/${thesis.id}/files/${kind}`;
}
