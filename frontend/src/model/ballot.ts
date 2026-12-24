import type { FormDetail } from "./form";

export interface Ballot {
  member_id: number;
  name: string;
  duty: string;
  ballot_duty: "Trưởng ban" | "Thư ký" | null;
  score: number | null;
  words: string | null;
  valid: boolean;
}

export interface BallotContent {
  thesis_id: number;
  meets_at: string | null;
  place: string | null;
  issued: number | null;
  unused: number | null;
  ballots: Ballot[];
  valid_count: number;
  invalid_count: number;
  average: number | null;
  average_words: string | null;
}

export type BallotForm = FormDetail<BallotContent>;

export const MAX_BALLOTS = 99;

export function isBallotMinutes(form: FormDetail): form is BallotForm {
  return form.kind === "ballot_minutes";
}

export function isScore(value: number): boolean {
  return value >= 0 && value <= 10 && Math.abs(value * 10 - Math.round(value * 10)) < 1e-9;
}

export interface Tally {
  valid: number;
  invalid: number;
  average: number | null;
}

// Tính trên số nguyên phần mười để làm tròn giống máy chủ.
export function tally(ballots: Ballot[]): Tally {
  const tenths = ballots.flatMap(({ valid, score }) => (valid && score !== null && isScore(score) ? [Math.round(score * 10)] : []));
  const total = tenths.reduce((sum, value) => sum + value, 0);
  return {
    valid: tenths.length,
    invalid: ballots.filter((ballot) => !ballot.valid).length,
    average: tenths.length > 0 ? Math.round(total / tenths.length) / 10 : null,
  };
}
