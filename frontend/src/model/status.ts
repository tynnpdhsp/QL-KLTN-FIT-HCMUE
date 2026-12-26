export type TagColor = "green" | "gold" | "red" | "blue" | "gray";

const COLORS: Record<string, TagColor> = {
  "Hoàn thành": "green",
  "Đã duyệt": "green",
  Đạt: "green",
  "Đang mở": "green",
  "Hoạt động": "green",
  "Đồng ý": "green",
  "Đã ký": "green",
  "Đã góp ý": "green",
  "Không đồng ý": "red",
  "Không duyệt": "red",
  "Không thông qua": "red",
  "Chưa đạt": "red",
  "Đã khóa": "red",
  "Thông qua": "green",
  "Phải chỉnh sửa": "blue",
  "Sắp họp": "blue",
  "Chưa quét": "blue",
};

export function colorOf(status: string): TagColor {
  if (status.startsWith("Chờ ")) {
    return "gold";
  }
  if (status.endsWith(" điểm")) {
    return "green";
  }
  return COLORS[status] ?? "gray";
}

export function deadlineStatus(deadline: { due_at: string | null; locked: boolean }): string {
  if (!deadline.due_at) {
    return "Chưa đặt hạn";
  }
  return deadline.locked ? "Đã khóa" : "Đang mở";
}
