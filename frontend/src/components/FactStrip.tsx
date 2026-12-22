import type { ReactNode } from "react";

export interface Fact {
  label: string;
  value: ReactNode;
  wide?: boolean;
}

export function FactStrip({ items }: { items: Fact[] }) {
  return (
    <dl className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
      {items.map((item) => (
        <div key={item.label} className={item.wide ? "sm:col-span-2" : ""}>
          <dt className="text-[15px] text-soft">{item.label}</dt>
          <dd className="mt-0.5 break-words">{item.value || "–"}</dd>
        </div>
      ))}
    </dl>
  );
}
