import type { Fact } from "./FactStrip";

export function FactRows({ items }: { items: Fact[] }) {
  return (
    <dl className="divide-y divide-line-soft">
      {items.map((item) => (
        <div key={item.label} className="grid grid-cols-[8.5rem_1fr] gap-x-3 py-2.5 sm:grid-cols-[11.5rem_1fr]">
          <dt className="text-soft">{item.label}</dt>
          <dd className="min-w-0 break-words">{item.value || "–"}</dd>
        </div>
      ))}
    </dl>
  );
}
