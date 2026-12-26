import type { Step } from "../../model/user";

export type Look = "done" | "here" | "failed" | "next";
export type Detour = "open" | "here" | "taken" | "closed";

interface Place {
  group: string;
  name: string;
  x: number;
  y: number;
  statuses?: string[];
}

export interface Stop extends Place {
  look: Look;
  step?: Step;
  line?: string;
  crossed: boolean;
}

export interface Route {
  stops: Stop[];
  detour: Detour;
  group?: string;
  failed: boolean;
}

const SUPERVISORS = ["Chờ GVHD chính", "Chờ GVHD phụ"];
const FAILED = ["Không đồng ý", "Không thông qua", "Chưa đạt"];

const PLACES: Place[] = [
  { group: "Đăng ký đề tài", name: "Đăng ký đề tài", x: 22, y: 182 },
  { group: "Đăng ký đề tài", name: "GVHD", x: 88, y: 182, statuses: SUPERVISORS },
  { group: "Đăng ký đề tài", name: "Bộ môn", x: 148, y: 182, statuses: ["Chờ Bộ môn"] },
  { group: "Đăng ký đề tài", name: "BCN Khoa", x: 214, y: 182, statuses: ["Chờ BCN Khoa"] },
  { group: "Đề cương", name: "Đề cương", x: 318, y: 124 },
  { group: "Đề cương", name: "GVHD", x: 384, y: 124, statuses: SUPERVISORS },
  { group: "Đề cương", name: "Bộ môn", x: 444, y: 124, statuses: ["Chờ Bộ môn"] },
  { group: "Đề cương", name: "BCN Khoa", x: 510, y: 124, statuses: ["Chờ BCN Khoa"] },
  { group: "Đề cương", name: "Hội đồng", x: 582, y: 124, statuses: ["Chờ hội đồng", "Không thông qua"] },
  { group: "Khóa luận", name: "Khóa luận", x: 690, y: 66 },
  { group: "Khóa luận", name: "Quét trùng lặp", x: 886, y: 66, statuses: ["Chưa quét", "Chưa đạt"] },
  { group: "Bảo vệ", name: "Bảo vệ", x: 968, y: 66 },
  { group: "Bảo vệ", name: "Hội đồng chấm", x: 1054, y: 66, statuses: ["Chờ kết quả"] },
  { group: "Bảo vệ", name: "Kiểm phiếu", x: 1150, y: 66 },
];

function lineTo(place: Place, before: Place): string {
  const climb = before.y === place.y ? "" : `H${place.x - 86}L${place.x - 28} ${place.y}`;
  return `M${before.x} ${before.y}${climb}H${place.x}`;
}

function detourOf(round: number | null, reached: number, status?: string): Detour {
  const submitted = reached > PLACES.findIndex((place) => place.name === "Khóa luận");
  if (round === 2) {
    return submitted ? "taken" : "here";
  }
  return submitted && status !== "Chưa đạt" ? "closed" : "open";
}

export function planRoute(steps: Step[], round: number | null): Route {
  const current = steps.find((step) => step.state === "current");
  const own = PLACES.filter((place) => place.group === current?.name);
  const here = own.find((place) => place.statuses?.includes(current?.status ?? "")) ?? own[0];
  const reached = here ? PLACES.indexOf(here) : PLACES.length;
  const detour = detourOf(round, reached, current?.status);
  const failed = FAILED.includes(current?.status ?? "");

  function lookOf(index: number): Look {
    if (index < reached || (index === reached && detour === "here")) {
      return "done";
    }
    if (index > reached) {
      return "next";
    }
    return failed ? "failed" : "here";
  }

  const stops = PLACES.map((place, index) => {
    const before = PLACES[index - 1];
    return {
      ...place,
      look: lookOf(index),
      step: steps.find((step) => step.name === place.name),
      line: before && lineTo(place, before),
      crossed: index <= reached,
    };
  });
  return { stops, detour, group: current?.name, failed };
}
