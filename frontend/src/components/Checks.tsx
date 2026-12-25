import { useField } from "./Field";

interface Item<T> {
  value: T;
  disabled?: boolean;
}

interface Props<T> {
  items: Item<T>[];
  values: T[];
  onToggle: (value: T) => void;
  label: string;
}

export function Checks<T extends string>({ items, values, onToggle, label }: Props<T>) {
  const { id, ...field } = useField();
  return (
    <div role="group" id={id} aria-label={label} {...field} className="grid gap-x-6 sm:grid-cols-2">
      {items.map(({ value, disabled }) => (
        <label key={value} className={`flex w-fit items-center gap-2.5 py-1 ${disabled ? "text-hint" : "cursor-pointer"}`}>
          <input
            type="checkbox"
            className="size-4 shrink-0 accent-primary"
            checked={values.includes(value)}
            disabled={disabled}
            onChange={() => onToggle(value)}
          />
          {value}
        </label>
      ))}
    </div>
  );
}
