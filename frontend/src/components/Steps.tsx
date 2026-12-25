import { Check, Clock3, X } from "lucide-react";
import { type LevelInfo, type LevelState, remarksOf } from "../model/form";
import { dateTime } from "../utils/format";

const LOOKS: Record<LevelState, { mark: string; text: string }> = {
  agreed: { mark: "bg-primary text-white", text: "Đồng ý" },
  rejected: { mark: "bg-danger text-white", text: "Không đồng ý" },
  waiting: { mark: "bg-[#fdf0cd] text-mark-ink", text: "Đang chờ" },
  next: { mark: "bg-[#e6ece8] text-soft", text: "Chưa tới lượt" },
};
const ICONS = { agreed: <Check />, rejected: <X />, waiting: <Clock3 />, next: null };

export function Steps({ steps, wide }: { steps: LevelInfo[]; wide?: boolean }) {
  return (
    <ol className={wide ? "lg:grid lg:grid-cols-4 lg:gap-x-6" : ""}>
      {steps.map((step, index) => (
        <li key={step.name} className={`relative flex gap-3 pb-5 last:pb-0 ${wide ? "lg:block lg:pb-0" : ""}`}>
          {index < steps.length - 1 && (
            <span
              className={`absolute top-7 bottom-0 left-[13px] w-px bg-line ${wide ? "lg:top-3.5 lg:-right-4 lg:bottom-auto lg:left-9 lg:h-px lg:w-auto" : ""}`}
            />
          )}
          <span
            className={`flex size-7 shrink-0 items-center justify-center rounded-full text-sm font-semibold [&>svg]:size-4 ${LOOKS[step.state].mark}`}
          >
            {ICONS[step.state] ?? index + 1}
          </span>
          <div className={`min-w-0 pt-0.5 ${wide ? "lg:pt-2.5" : ""}`}>
            <p className="font-medium">{step.name}</p>
            <p className="text-[15px] text-soft">
              {step.person ? `${LOOKS[step.state].text}, ${step.person}` : LOOKS[step.state].text}
            </p>
            {step.at && <p className="text-[15px] text-soft">{dateTime(step.at)}</p>}
            {(step.comment || step.note) && (
              <p className="mt-1.5 w-fit rounded-control bg-page px-3 py-2 whitespace-pre-line">{remarksOf(step.comment, step.note)}</p>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}
