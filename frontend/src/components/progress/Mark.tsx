import type { Step } from "../../model/user";
import type { Look } from "./route";

const HERE = {
  here: { halo: "fill-mark/20", ring: "stroke-mark" },
  failed: { halo: "fill-danger/20", ring: "stroke-danger" },
};

export function toneOf(step: Step, failed: boolean): string {
  if (step.state !== "current") {
    return "text-soft";
  }
  return failed ? "font-semibold text-danger" : "font-semibold text-mark-ink";
}

export function Mark({ look, big }: { look: Look; big: boolean }) {
  if (look === "here" || look === "failed") {
    return (
      <>
        <circle r={big ? 20 : 17} className={HERE[look].halo} />
        <circle r={big ? 11 : 9} strokeWidth={big ? 7 : 6} className={`fill-white ${HERE[look].ring}`} />
      </>
    );
  }
  if (big && look === "done") {
    return (
      <>
        <circle r={13} className="fill-primary" />
        <path d="m-5.5.5 4 4 7-8.5" fill="none" stroke="#ffffff" strokeWidth={2.6} strokeLinecap="round" strokeLinejoin="round" />
      </>
    );
  }
  return <circle r={big ? 12 : 5.5} strokeWidth={3} className={`fill-white ${look === "done" ? "stroke-primary" : "stroke-[#84948c]"}`} />;
}
