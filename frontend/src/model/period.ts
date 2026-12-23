export interface Period {
  id: number;
  year: string;
  remind_days: number | null;
  max_file_mb: number | null;
  extension_months: number | null;
  extension_until: string | null;
  ended_on: string | null;
  current: boolean;
}

export interface Deadline {
  id: number;
  name: string;
  round: number | null;
  required: boolean;
  due_at: string | null;
  locked: boolean;
}

export interface Round {
  id: number;
  number: number;
  year: string;
  ended: boolean;
}

export function roundName(round: Round): string {
  return `Đợt báo cáo ${round.number}, ${round.year}`;
}

export function schoolYear(start: number): string {
  return `${start} – ${start + 1}`;
}

export function periodStatus(period: Period): "Đang mở" | "Đã kết thúc" {
  return period.ended_on ? "Đã kết thúc" : "Đang mở";
}

export function endsPeriod(deadline: Deadline): boolean {
  return deadline.name === "Nộp bản hoàn chỉnh" && deadline.round === 2;
}

export function isWithin(value: number | null, low: number, high: number): value is number {
  return value !== null && Number.isInteger(value) && value >= low && value <= high;
}
