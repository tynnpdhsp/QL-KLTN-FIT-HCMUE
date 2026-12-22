export interface RemunerationNumbers {
  supervised: number;
  paid: number;
  chair: number;
  secretary: number;
  reviewer: number;
}

export interface RemunerationRow extends RemunerationNumbers {
  lecturer: { id: number; name: string; degree: string | null };
  adjusted: boolean;
}

export interface RemunerationTable {
  year: string;
  round: number;
  limit: number;
  rows: RemunerationRow[];
  total: RemunerationNumbers;
}
