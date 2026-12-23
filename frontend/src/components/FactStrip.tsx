import type { ReactNode } from "react";

export interface Fact {
  label: string;
  value: ReactNode;
  wide?: boolean;
  double?: boolean;
}

function span({ wide, double }: Fact): string {
  return wide ? "col-span-full" : double ? "@md:col-span-2" : "";
}

export function FactStrip({ items }: { items: Fact[] }) {
  return (
    <div className="@container">
      <dl className="grid gap-x-6 gap-y-4 @md:grid-cols-2 @[37.5rem]:grid-cols-3">
        {items.map((item) => (
          <div key={item.label} className={span(item)}>
            <dt className="text-[15px] text-soft">{item.label}</dt>
            <dd className="mt-0.5 break-words">{item.value || "–"}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
