import type { Step } from "../model/user";
import { NarrowRoute } from "./progress/NarrowRoute";
import { planRoute } from "./progress/route";
import { WideRoute } from "./progress/WideRoute";

export function ProgressMap({ steps, round }: { steps: Step[]; round: number | null }) {
  const route = planRoute(steps, round);
  return (
    <div className="@container">
      <div className="relative px-4.5 py-4.5 sm:px-8">
        <h2 className="mb-4 text-lg font-semibold @min-[69rem]:absolute @min-[69rem]:top-5">Tiến trình khóa luận</h2>
        <div className="hidden @min-[69rem]:block">
          <WideRoute {...route} />
        </div>
        <div className="@min-[69rem]:hidden">
          <NarrowRoute {...route} />
        </div>
      </div>
    </div>
  );
}
