export function Count({ value }: { value?: number }) {
  return value ? (
    <span className="min-w-5.5 rounded-full bg-gold px-1.5 text-center text-[13px] leading-5.5 font-semibold text-gold-ink tabular-nums">{value}</span>
  ) : null;
}
