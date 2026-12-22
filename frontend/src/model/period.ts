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
