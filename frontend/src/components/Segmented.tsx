interface Item<T> {
  value: T;
  label: string;
}

interface Props<T> {
  items: Item<T>[];
  value: T;
  onChange: (value: T) => void;
  label?: string;
}

export function Segmented<T extends string>({ items, value, onChange, label }: Props<T>) {
  return (
    <div role="radiogroup" aria-label={label} className="flex w-full max-w-90 rounded-control border border-line p-0.75">
      {items.map((item) => (
        <button
          key={item.value}
          type="button"
          role="radio"
          aria-checked={item.value === value}
          onClick={() => onChange(item.value)}
          className={`min-h-9 flex-auto rounded-[4px] px-3 whitespace-nowrap ${
            item.value === value ? "bg-primary font-semibold text-white" : "text-soft hover:text-ink"
          }`}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
