import { Check } from "lucide-react";
import { doneText, percentOf, type StudentProgress, weekOf } from "../../model/progress";
import { Panel } from "../Panel";
import { PercentBar } from "./PercentBar";

export function PlanPanel({ progress, empty }: { progress: StudentProgress; empty: string }) {
  const { plan, reports } = progress;
  const done = reports[0]?.task_ids ?? [];
  const percent = percentOf(done.length, plan.length);
  return (
    <Panel title="Kế hoạch thực hiện">
      {percent === null ? (
        <p className="text-pretty text-soft">{empty}</p>
      ) : (
        <>
          <p className="mb-2 flex items-baseline justify-between gap-3">
            <span className="text-[22px] leading-tight font-semibold tabular-nums">{percent}%</span>
            <span className="text-soft">Đã xong {doneText(done.length, plan.length)}</span>
          </p>
          <PercentBar percent={percent} />
          <ol className="mt-5 space-y-3.5">
            {plan.map((task) => {
              const finished = done.includes(task.id);
              return (
                <li key={task.id} className="flex gap-3">
                  <span
                    className={`mt-0.5 flex size-5.5 shrink-0 items-center justify-center rounded-full [&>svg]:size-3.5 ${
                      finished ? "bg-primary text-white" : "border border-line"
                    }`}
                  >
                    {finished && <Check strokeWidth={3} aria-label="Đã xong" />}
                  </span>
                  <div className="min-w-0">
                    <p className="text-[15px] text-soft">{weekOf(task)}</p>
                    <p className="whitespace-pre-line">{task.task}</p>
                    {task.note && <p className="text-[15px] whitespace-pre-line text-soft">{task.note}</p>}
                  </div>
                </li>
              );
            })}
          </ol>
        </>
      )}
    </Panel>
  );
}
