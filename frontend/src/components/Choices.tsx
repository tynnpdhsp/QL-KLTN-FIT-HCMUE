import { useId } from "react";
import { useField } from "./Field";
import type { Option } from "./inputs";

interface Props<T> {
  options: Option<T>[];
  value: T | null;
  onChange: (value: T) => void;
  label: string;
}

export function Choices<T extends string | number>({ options, value, onChange, label }: Props<T>) {
  const name = useId();
  const { id, ...field } = useField();
  return (
    <div role="radiogroup" id={id} aria-label={label} {...field} className="space-y-1">
      {options.map((option) => (
        <label key={option.value} className="flex w-fit cursor-pointer items-start gap-2.5 py-1">
          <input
            type="radio"
            name={name}
            className="mt-1 size-4 shrink-0 accent-primary"
            checked={option.value === value}
            onChange={() => onChange(option.value)}
          />
          {option.label}
        </label>
      ))}
    </div>
  );
}
