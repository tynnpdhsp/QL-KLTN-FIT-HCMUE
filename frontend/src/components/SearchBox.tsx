import { Search } from "lucide-react";
import { TextInput } from "./inputs";

interface Props {
  label: string;
  value: string;
  onChange: (value: string) => void;
}

export function SearchBox({ label, value, onChange }: Props) {
  return (
    <div className="relative w-full [&>input]:pl-10">
      <Search className="pointer-events-none absolute top-1/2 left-3 size-[18px] -translate-y-1/2 text-soft" />
      <TextInput type="search" aria-label={label} placeholder={label} value={value} onChange={onChange} />
    </div>
  );
}
