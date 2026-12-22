export type ScanStatus = "Chưa quét" | "Đạt" | "Chưa đạt";

export interface Scan {
  percent: number;
  result: "Đạt" | "Chưa đạt";
}

export interface MyThesis {
  id: number;
  submitted_at: string;
  scan: Scan | null;
}

export interface ThesisState {
  round: number | null;
  deadline: { due_at: string | null; locked: boolean } | null;
  max_file_mb: number;
  thesis: MyThesis | null;
  earlier: MyThesis[];
}

export interface ThesisRow {
  id: number;
  student: { code: string; name: string };
  topic: string;
  submitted_at: string;
  scan: Scan | null;
}
