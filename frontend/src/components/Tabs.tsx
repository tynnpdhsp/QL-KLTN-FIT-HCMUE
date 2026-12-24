interface Item<T> {
  value: T;
  label: string;
  count?: number;
}

interface Props<T> {
  items: Item<T>[];
  value: T;
  onChange: (value: T) => void;
  label: string;
}

export function Tabs<T extends string>({ items, value, onChange, label }: Props<T>) {
  return (
    <div role="radiogroup" aria-label={label} className="flex max-w-full gap-5 overflow-x-auto [scrollbar-width:none] sm:gap-8">
      {items.map((item) => {
        const chosen = item.value === value;
        return (
          <button
            key={item.value}
            type="button"
            role="radio"
            aria-checked={chosen}
            onClick={() => onChange(item.value)}
            className={`flex h-13 shrink-0 items-center gap-2 border-y-3 border-t-transparent whitespace-nowrap focus-visible:-outline-offset-2 ${
              chosen ? "border-b-gold-dark font-semibold text-primary" : "border-b-transparent text-soft hover:text-ink"
            }`}
          >
            {item.label}
            {item.count !== undefined && <span className="font-normal text-soft tabular-nums">{item.count}</span>}
          </button>
        );
      })}
    </div>
  );
}
