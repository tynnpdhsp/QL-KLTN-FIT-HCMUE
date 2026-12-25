import { CalendarDays } from "lucide-react";
import { type InputHTMLAttributes, type TextareaHTMLAttributes, useRef, useState } from "react";
import { date as showDate } from "../utils/format";
import { useField } from "./Field";

type Native<T> = Omit<T, "value" | "onChange">;

interface TextProps extends Native<InputHTMLAttributes<HTMLInputElement>> {
  value: string;
  onChange: (value: string) => void;
}

export function TextInput({ value, onChange, ...rest }: TextProps) {
  return (
    <input type="text" {...useField()} {...rest} className="control" value={value} onChange={(event) => onChange(event.target.value)} />
  );
}

interface TextAreaProps extends Native<TextareaHTMLAttributes<HTMLTextAreaElement>> {
  value: string;
  onChange: (value: string) => void;
}

export function TextArea({ value, onChange, rows = 4, ...rest }: TextAreaProps) {
  return (
    <textarea {...useField()} {...rest} rows={rows} className={`control block resize-y ${rows === 1 ? "field-sizing-content" : ""}`} value={value} onChange={(event) => onChange(event.target.value)} />
  );
}

interface NumberProps extends Native<InputHTMLAttributes<HTMLInputElement>> {
  value: number | null;
  onChange: (value: number | null) => void;
}

function numberOf(text: string): number | null {
  return text.trim() === "" ? null : Number(text.trim().replace(",", "."));
}

export function NumberInput({ value, onChange, ...rest }: NumberProps) {
  const [text, setText] = useState(value === null ? "" : String(value).replace(".", ","));
  const shown = Object.is(numberOf(text), value) ? text : value === null ? "" : String(value).replace(".", ",");
  return (
    <input
      type="text"
      inputMode="decimal"
      autoComplete="off"
      {...useField()}
      {...rest}
      className="control tabular-nums"
      value={shown}
      onChange={(event) => {
        setText(event.target.value);
        onChange(numberOf(event.target.value));
      }}
    />
  );
}

export interface Option<T> {
  value: T;
  label: string;
}

interface SelectProps<T> {
  options: Option<T>[];
  value: T | null;
  onChange: (value: T | null) => void;
  placeholder?: string;
  label?: string;
}

export function Select<T extends string | number>({ options, value, onChange, placeholder, label }: SelectProps<T>) {
  return (
    <select
      {...useField()}
      aria-label={label}
      className="control appearance-none bg-[url('/chevron.svg')] bg-[position:right_12px_center] bg-no-repeat pr-9"
      value={value === null ? "" : String(value)}
      onChange={(event) => onChange(options.find((option) => String(option.value) === event.target.value)?.value ?? null)}
    >
      {placeholder !== undefined && <option value="">{placeholder}</option>}
      {options.map((option) => (
        <option key={option.value} value={String(option.value)}>
          {option.label}
        </option>
      ))}
    </select>
  );
}

const HOURS = Array.from({ length: 24 }, (_, hour) => String(hour).padStart(2, "0"));
const MINUTES = ["00", "15", "30", "45", "59"];

function isoOf(text: string): string | null {
  const match = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(text.trim());
  if (!match) {
    return null;
  }
  const [, day = "", month = "", year = ""] = match;
  const iso = `${year}-${month.padStart(2, "0")}-${day.padStart(2, "0")}`;
  const parsed = new Date(`${iso}T00:00:00Z`);
  return !Number.isNaN(parsed.getTime()) && parsed.toISOString().startsWith(iso) ? iso : null;
}

interface DateTimeProps {
  value: string | null;
  onChange: (value: string | null, text: string) => void;
  dateOnly?: boolean;
  defaultTime?: string;
}

export function DateTimeInput({ value, onChange, dateOnly, defaultTime = "23:59" }: DateTimeProps) {
  const picker = useRef<HTMLInputElement>(null);
  const [text, setText] = useState(showDate(value));
  const [time, setTime] = useState(value?.slice(11, 16) || defaultTime);
  const [hour = "23", minute = "59"] = time.split(":");
  const minutes = MINUTES.includes(minute) ? MINUTES : [...MINUTES, minute].sort();

  function change(nextText: string, nextTime: string) {
    setText(nextText);
    setTime(nextTime);
    const day = isoOf(nextText);
    onChange(day && (dateOnly ? day : `${day}T${nextTime}`), nextText.trim());
  }

  return (
    <div className="flex flex-wrap gap-2">
      <div className="relative min-w-0 flex-1 basis-40">
        <input
          type="text"
          inputMode="numeric"
          placeholder="dd/mm/yyyy"
          autoComplete="off"
          {...useField()}
          className="control pr-11 tabular-nums"
          value={text}
          onChange={(event) => change(event.target.value, time)}
        />
        <button
          type="button"
          aria-label="Mở lịch"
          className="absolute inset-y-0 right-0 flex w-10 items-center justify-center text-soft hover:text-primary"
          onClick={() => picker.current?.showPicker()}
        >
          <CalendarDays className="size-[18px]" />
        </button>
        <input
          ref={picker}
          type="date"
          tabIndex={-1}
          aria-hidden="true"
          className="pointer-events-none absolute right-0 bottom-0 size-0 opacity-0"
          value={isoOf(text) ?? ""}
          onChange={(event) => change(showDate(event.target.value), time)}
        />
      </div>
      {!dateOnly && (
        <div className="flex items-center gap-1.5">
          <select aria-label="Giờ" className="control w-16 px-2 text-center" value={hour} onChange={(event) => change(text, `${event.target.value}:${minute}`)}>
            {HOURS.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
          :
          <select aria-label="Phút" className="control w-16 px-2 text-center" value={minute} onChange={(event) => change(text, `${hour}:${event.target.value}`)}>
            {minutes.map((item) => (
              <option key={item}>{item}</option>
            ))}
          </select>
        </div>
      )}
    </div>
  );
}
