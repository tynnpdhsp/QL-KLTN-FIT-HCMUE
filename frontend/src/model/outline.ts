export interface PlannedTask {
  week: string;
  task: string;
  note: string | null;
}

export interface OutlineContent {
  weeks: number | null;
  tasks: PlannedTask[];
  docx: boolean;
  pdf: boolean;
  deadline: { due_at: string | null; locked: boolean };
}

export interface OutlineMinutesContent {
  progress: string | null;
  title_opinion: string | null;
  content_opinion: string | null;
  conclusion: string | null;
  allow_resubmit: boolean | null;
}
