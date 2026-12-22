import type { Department } from "./user";

export type TopicStatus = "Chờ duyệt" | "Đã duyệt" | "Không duyệt" | "Đã gỡ";

export interface Topic {
  id: number;
  title: string;
  description: string;
  status: TopicStatus;
  comment: string | null;
  taken: boolean;
  department: Department;
  lecturer: { id: number; name: string; email: string };
  student: { id: number; name: string; code: string } | null;
}

export interface OpenTopics {
  topics: Topic[];
  registration: { topic_id: number; status: string } | null;
}
