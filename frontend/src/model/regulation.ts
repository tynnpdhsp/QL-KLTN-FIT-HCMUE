export const RANKS = ["Thạc sĩ", "Tiến sĩ", "Phó giáo sư", "Giáo sư"];
export const MAX_QUOTA = 100;

export interface Regulation {
  quotas: { rank: string; max_students: number | null }[];
  max_paid_topics: number;
  pass_score: number;
  effective_on: string;
}
