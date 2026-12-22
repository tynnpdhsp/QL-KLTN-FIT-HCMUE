export interface Ballot {
  member_id: number;
  score: number | null;
  valid: boolean;
}

export interface BallotContent {
  issued: number | null;
  unused: number | null;
  ballots: Ballot[];
  valid_count: number;
  invalid_count: number;
  average: number | null;
}
