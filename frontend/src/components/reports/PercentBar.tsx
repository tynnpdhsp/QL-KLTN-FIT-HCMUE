export function PercentBar({ percent }: { percent: number }) {
  return (
    <span role="progressbar" aria-label="Tiến độ" aria-valuenow={percent} className="block h-2 overflow-hidden rounded-full bg-line-soft">
      <span className="block h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
    </span>
  );
}
