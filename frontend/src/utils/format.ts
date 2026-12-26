const ZONE = "Asia/Ho_Chi_Minh";

export function today(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: ZONE }).format(new Date());
}

export function nowText(): string {
  const time = new Intl.DateTimeFormat("en-GB", { timeZone: ZONE, timeStyle: "short" }).format(new Date());
  return `${today()}T${time}`;
}

export function date(value: string | null | undefined): string {
  if (!value) {
    return "";
  }
  const [year, month, day] = value.slice(0, 10).split("-");
  return `${day}/${month}/${year}`;
}

export function dateTime(value: string | null | undefined): string {
  return value ? `${value.slice(11, 16)} ${date(value)}` : "";
}

export function longDate(value: string | null | undefined): string {
  const [year, month, day] = value?.slice(0, 10).split("-").map(Number) ?? [];
  return `${day ?? "……"} tháng ${month ?? "……"} năm ${year ?? "……"}`;
}

export function timeOnDay(value: string | null | undefined): string {
  return value ? `${value.slice(11, 16)}, ngày ${date(value)}` : "";
}

function daysTo(value: string): number {
  return Math.round((Date.parse(value.slice(0, 10)) - Date.parse(today())) / 86_400_000);
}

export function daysLeft(value: string): string {
  const days = daysTo(value);
  if (days > 0) {
    return `còn ${days} ngày`;
  }
  return days === 0 ? "hạn hôm nay" : `quá hạn ${-days} ngày`;
}

export function daysAgo(value: string): string {
  const days = -daysTo(value);
  if (days > 1) {
    return `${days} ngày trước`;
  }
  return days === 1 ? "hôm qua" : "hôm nay";
}

export function twoDigitDate(value: string | null | undefined): string {
  const [year, month, day] = value?.slice(0, 10).split("-") ?? [];
  return `${day ?? "……"} tháng ${month ?? "……"} năm ${year ?? "……"}`;
}

export function score(value: number | string | null | undefined): string {
  if (value === null || value === undefined) {
    return "–";
  }
  return Number(value).toLocaleString("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}

export function extensionOf(name: string): string {
  return /\.[^.]+$/.exec(name)?.[0].toLowerCase() ?? "";
}

export function fileSize(bytes: number): string {
  if (bytes < 1024 * 1024) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }
  return `${(bytes / 1024 / 1024).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} MB`;
}
