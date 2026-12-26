import { Link } from "react-router";
import type { Step } from "../../model/user";
import { Mark, toneOf } from "./Mark";
import type { Detour, Route, Stop } from "./route";

const GONE = "stroke-primary";
const AHEAD = "stroke-[#cbd6d0]";
const DETOUR = "M690 66 746 122H788L844 66";

function DetourLine({ detour }: { detour: Detour }) {
  if (detour === "closed") {
    return null;
  }
  if (detour === "open") {
    return <path d={DETOUR} className="stroke-mark" strokeWidth={3} strokeDasharray="7 7" />;
  }
  return (
    <>
      <path d={`${DETOUR}H886`} className={AHEAD} />
      <path d={detour === "here" ? "M690 66 746 122H767" : `${DETOUR}H886`} className={GONE} />
    </>
  );
}

function DetourStop({ detour }: { detour: Detour }) {
  if (detour === "closed") {
    return null;
  }
  const here = detour === "here";
  if (detour === "open") {
    return (
      <Link to="/extension" className="group">
        <g transform="translate(767 122)">
          <rect x={-90} y={-12} width={180} height={46} fill="transparent" />
          <circle r={6} strokeWidth={3} className="fill-white stroke-mark" />
          <text y={27} textAnchor="middle" className="fill-current text-[13px] text-mark-ink group-hover:underline">
            Gia hạn sang đợt báo cáo 2
          </text>
        </g>
      </Link>
    );
  }
  return (
    <g transform="translate(767 122)">
      <Mark look={here ? "here" : "done"} big={here} />
      <text y={here ? 39 : 27} textAnchor="middle" className={`fill-current text-[13px] text-mark-ink ${here ? "font-semibold" : ""}`}>
        Đợt báo cáo 2
      </text>
    </g>
  );
}

function BigStop({ stop, step, failed, first }: { stop: Stop; step: Step; failed: boolean; first: boolean }) {
  const place = first ? { x: -13 } : { textAnchor: "middle" as const };
  return (
    <Link to={step.path} className="group" aria-current={step.state === "current" ? "step" : undefined}>
      <g transform={`translate(${stop.x} ${stop.y})`}>
        <rect x={first ? -20 : -50} y={-60} width={first ? 122 : 100} height={77} fill="transparent" />
        <Mark look={stop.look} big />
        <text {...place} y={-43} className={`fill-current font-semibold group-hover:underline ${step.state === "next" ? "text-soft" : "text-ink"}`}>
          {step.name}
        </text>
        <text {...place} y={-25} className={`fill-current text-sm ${toneOf(step, failed)}`}>
          {step.status}
        </text>
      </g>
    </Link>
  );
}

function SmallStop({ stop }: { stop: Stop }) {
  const here = stop.look === "here" || stop.look === "failed";
  const tone = here ? `font-semibold ${stop.look === "failed" ? "text-danger" : "text-mark-ink"}` : "text-soft";
  return (
    <g transform={`translate(${stop.x} ${stop.y})`}>
      <Mark look={stop.look} big={false} />
      <text y={here ? 34 : 27} textAnchor="middle" className={`fill-current text-[13px] ${tone}`}>
        {stop.name}
      </text>
    </g>
  );
}

export function WideRoute({ stops, detour, failed }: Route) {
  const extended = detour === "here" || detour === "taken";
  return (
    <svg viewBox="0 0 1182 214" role="group" aria-label="Tiến trình khóa luận" className="block h-auto w-full overflow-visible">
      <g fill="none" strokeWidth={8} strokeLinecap="round" strokeLinejoin="round">
        {stops.map(
          (stop) =>
            stop.line && (
              <path key={stop.x} d={stop.line} className={stop.crossed && !(extended && stop.name === "Quét trùng lặp") ? GONE : AHEAD} />
            ),
        )}
        <DetourLine detour={detour} />
      </g>
      <DetourStop detour={detour} />
      {stops.map((stop, index) =>
        stop.step ? (
          <BigStop key={stop.x} stop={stop} step={stop.step} failed={failed} first={index === 0} />
        ) : (
          <SmallStop key={stop.x} stop={stop} />
        ),
      )}
    </svg>
  );
}
