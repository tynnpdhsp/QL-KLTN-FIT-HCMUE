import { Check } from "lucide-react";
import { Link } from "react-router";
import type { Step } from "../model/user";
import { StatusTag } from "./Tag";

const MARKS: Record<Step["state"], string> = {
  done: "bg-primary text-white",
  current: "bg-white text-primary ring-2 ring-primary",
  next: "bg-[#e2e8f0] text-[#334155]",
};

export function Stepper({ steps }: { steps: Step[] }) {
  return (
    <ol className="grid md:grid-cols-4">
      {steps.map((step, index) => (
        <li key={step.name} className="relative">
          {index < steps.length - 1 && (
            <span
              className={`absolute max-md:top-14 max-md:bottom-[-12px] max-md:left-8 max-md:w-0.5 md:top-9 md:right-[-12px] md:left-18 md:h-0.5 ${
                step.state === "done" ? "bg-primary" : "bg-line"
              }`}
            />
          )}
          <Link to={step.path} className="flex h-full gap-4 px-4 py-4 hover:bg-head sm:px-6 md:flex-col md:gap-3 md:py-5">
            <span className={`relative z-1 flex size-8 shrink-0 items-center justify-center rounded-full font-semibold ${MARKS[step.state]}`}>
              {step.state === "done" ? <Check className="size-[18px]" /> : index + 1}
            </span>
            <span>
              <span className={`block ${step.state === "next" ? "text-soft" : "font-semibold"}`}>{step.name}</span>
              <span className="mt-1.5 block">
                <StatusTag status={step.status} />
              </span>
            </span>
          </Link>
        </li>
      ))}
    </ol>
  );
}
