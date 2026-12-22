interface Item<T> {
  value: T;
  label: string;
  count?: number;
}

interface Props<T> {
  items: Item<T>[];
  value: T;
  onChange: (value: T) => void;
  label?: string;
}

export function Segmented<T extends string>({ items, value, onChange, label }: Props<T>) {
  return (
    <div role="radiogroup" aria-label={label} className="flex max-w-full gap-0.5 overflow-x-auto rounded-control bg-page p-0.5">
      {items.map((item) => (
        <button
          key={item.value}
          type="button"
          role="radio"
          aria-checked={item.value === value}
          onClick={() => onChange(item.value)}
          className={`min-h-8 rounded-[5px] px-3 whitespace-nowrap transition-colors ${
            item.value === value ? "bg-white text-primary shadow-panel" : "text-soft hover:text-ink"
          }`}
        >
          {item.count === undefined ? item.label : `${item.label} (${item.count})`}
        </button>
      ))}
    </div>
  );
}
