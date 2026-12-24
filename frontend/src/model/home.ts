import type { Deadline, Home } from "./user";

export interface Work {
  path: string;
  what: string;
  note: string;
  action: string;
}

export const WORKS: Work[] = [
  {
    path: "/scans",
    what: "khóa luận chưa quét",
    note: "Nhập kết quả quét trùng lặp để hội đồng chấm được khóa luận.",
    action: "Nhập kết quả quét",
  },
  {
    path: "/approvals",
    what: "mẫu chờ xác nhận",
    note: "Xem nội dung mẫu, ghi ý kiến rồi ký.",
    action: "Xác nhận mẫu",
  },
  {
    path: "/topic-reviews",
    what: "đề tài chờ duyệt",
    note: "Đề tài được duyệt thì SV mới đăng ký được.",
    action: "Duyệt đề tài",
  },
  {
    path: "/outline-minutes",
    what: "biên bản đề cương cần lập",
    note: "Nhập tiến trình họp và kết luận của hội đồng rồi ký.",
    action: "Lập biên bản đề cương",
  },
  {
    path: "/ballots",
    what: "biên bản kiểm phiếu cần lập",
    note: "Nhập điểm của từng phiếu, hệ thống tính điểm trung bình.",
    action: "Lập biên bản kiểm phiếu",
  },
];

const FIRST_DEADLINES: Record<string, string> = {
  "Đăng ký đề tài": "Đăng ký đề tài",
  "Đề cương": "Nộp đề cương",
  "Khóa luận": "Nộp khóa luận",
  "Bảo vệ": "Nộp bản hoàn chỉnh",
};

export function ownDeadlines({ deadlines, steps, round }: Home): Deadline[] {
  const own = deadlines.filter((item) => item.round === null || item.round === (round ?? 1));
  const current = steps.find((step) => step.state === "current")?.name ?? "Bảo vệ";
  const first = own.findIndex((item) => item.name === FIRST_DEADLINES[current]);
  return own.slice(Math.max(0, first)).map((item) => ({ ...item, round: null }));
}

export function comingDeadline(deadlines: Deadline[], { steps, task }: Home): Deadline | undefined {
  const open = deadlines.filter((item) => item.due_at && !item.locked);
  if (steps.length > 0) {
    return open.find((item) => item.due_at === task?.due_at);
  }
  return open.sort((a, b) => (a.due_at ?? "").localeCompare(b.due_at ?? ""))[0];
}
