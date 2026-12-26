import type { Page } from "../app/routes";

const FOLDED: Page["group"][] = ["Đề tài", "Khóa luận", "Hội đồng", "Thiết lập"];

export interface MenuItem {
  label: string;
  pages: Page[];
}

export function menuOf(pages: Page[]): MenuItem[] {
  const items: MenuItem[] = [];
  for (const page of pages) {
    const same = FOLDED.includes(page.group) && items.find((item) => item.pages[0]?.group === page.group);
    if (same) {
      same.label = page.group;
      same.pages.push(page);
    } else {
      items.push({ label: page.label, pages: [page] });
    }
  }
  return items;
}

export type Fit = "roomy" | "crowded" | "packed";

const ROOMY = 5;
const CROWDED = 7;

export function fitOf(pages: Page[]): Fit {
  const items = menuOf(pages).length;
  if (items <= ROOMY) {
    return "roomy";
  }
  return items <= CROWDED ? "crowded" : "packed";
}

export const NARROW_ONLY: Record<Fit, string> = {
  roomy: "xl:hidden",
  crowded: "min-[85rem]:hidden",
  packed: "",
};

export const WIDE_ONLY: Record<Fit, string> = {
  roomy: "xl:flex",
  crowded: "min-[85rem]:flex",
  packed: "",
};

export const SCHOOL: Record<Fit, string> = {
  roomy: "hidden sm:block xl:hidden min-[85rem]:block",
  crowded: "hidden sm:block min-[85rem]:hidden",
  packed: "hidden sm:block",
};
