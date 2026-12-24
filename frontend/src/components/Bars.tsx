import type { Bar } from "../model/user";

interface Props {
  bars: Bar[];
  unit: string;
}

export function Bars({ bars, unit }: Props) {
  const total = bars.reduce((sum, bar) => sum + bar.value, 0);
  const most = Math.max(1, ...bars.map((bar) => bar.value));
  const share = (value: number) => (total > 0 ? Math.round((value / total) * 100) : 0);
  return (
    <dl className="space-y-1">
      {bars.map((bar) => (
        <div key={bar.label} className="group relative grid grid-cols-[minmax(0,9.5rem)_1fr_2rem] items-center gap-3 py-1.5 sm:grid-cols-[minmax(0,14rem)_1fr_2rem] sm:gap-4">
          <dt className="leading-snug text-pretty">{bar.label}</dt>
          <dd className="contents">
            <span className="h-3.5 rounded-r-[4px] bg-page">
              <span
                className="block h-full rounded-r-[4px] bg-primary transition-colors group-hover:bg-primary-dark"
                style={{ width: `${(bar.value / most) * 100}%` }}
              />
            </span>
            <span className="text-right font-medium tabular-nums">{bar.value}</span>
          </dd>
          <span className="pointer-events-none absolute right-10 bottom-full z-10 rounded-control bg-ink px-2.5 py-1 text-sm whitespace-nowrap text-white opacity-0 transition-opacity group-hover:opacity-100">
            {bar.value} trên {total} {unit}, {share(bar.value)}%
          </span>
        </div>
      ))}
    </dl>
  );
}
