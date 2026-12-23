import type { Department } from "./user";

export type TopicStatus = "Chờ duyệt" | "Đã duyệt" | "Không duyệt" | "Đã gỡ";

export interface StudentBrief {
  id: number;
  code: string;
  name: string;
}

export interface Topic {
  id: number;
  title: string;
  description: string;
  status: TopicStatus;
  comment: string | null;
  taken: boolean;
  department: Department;
  lecturer: { id: number; name: string; email: string };
  student: StudentBrief | null;
}

export interface OpenTopics {
  topics: Topic[];
  registration: { topic_id: number; status: string } | null;
}

export function registrationText(topic: Topic): "Đã có SV" | "Còn trống" {
  return topic.taken ? "Đã có SV" : "Còn trống";
}

export function holdsTopic(registration: OpenTopics["registration"]): boolean {
  return registration !== null && (registration.status.startsWith("Chờ ") || registration.status === "Hoàn thành");
}
