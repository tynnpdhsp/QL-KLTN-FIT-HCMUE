import type { Page } from "../app/routes";

export const FOLDED = "Thiết lập";

export type Fit = "roomy" | "crowded" | "packed";

const ROOMY = 5;
const CROWDED = 7;

export function fitOf(pages: Page[]): Fit {
  const direct = pages.filter((page) => page.group !== FOLDED).length;
  const items = direct + Number(direct < pages.length);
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
