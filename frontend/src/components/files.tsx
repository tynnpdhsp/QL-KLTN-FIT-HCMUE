import { Download, FileText, X } from "lucide-react";
import { type ReactNode, useRef } from "react";
import { fileUrl } from "../services/api";
import { fileSize } from "../utils/format";
import { Button } from "./Button";
import { useField } from "./Field";

interface InputProps {
  accept: string;
  file: File | null;
  onChange: (file: File | null) => void;
  current?: ReactNode;
}

export function FileInput({ accept, file, onChange, current }: InputProps) {
  const input = useRef<HTMLInputElement>(null);
  const { id, ...field } = useField();
  return (
    <div className="flex min-h-[54px] items-center gap-3 rounded-control border border-line px-3 py-1.5">
      <input
        ref={input}
        id={id}
        type="file"
        accept={accept}
        className="sr-only"
        tabIndex={-1}
        onChange={(event) => {
          onChange(event.target.files?.[0] ?? null);
          event.target.value = "";
        }}
      />
      <FileText className="size-5 shrink-0 text-soft" />
      <div className="min-w-0 flex-1">
        {file ? (
          <>
            <p className="truncate">{file.name}</p>
            <p className="text-sm text-soft">{fileSize(file.size)}</p>
          </>
        ) : (
          (current ?? <p className="text-hint">Chưa chọn tệp</p>)
        )}
      </div>
      {file && <Button kind="text" icon={<X />} aria-label="Bỏ chọn tệp" onClick={() => onChange(null)} />}
      <Button {...field} onClick={() => input.current?.click()}>
        {file || current ? "Đổi tệp" : "Chọn tệp"}
      </Button>
    </div>
  );
}

interface ListProps {
  accept: string;
  files: File[];
  onChange: (files: File[]) => void;
}

export function FilesInput({ accept, files, onChange }: ListProps) {
  const input = useRef<HTMLInputElement>(null);
  const { id, ...field } = useField();
  return (
    <div className="rounded-control border border-line">
      <input
        ref={input}
        id={id}
        type="file"
        multiple
        accept={accept}
        className="sr-only"
        tabIndex={-1}
        onChange={(event) => {
          onChange([...files, ...(event.target.files ?? [])]);
          event.target.value = "";
        }}
      />
      {files.length > 0 && (
        <ul className="divide-y divide-line-soft border-b border-line-soft">
          {files.map((file, index) => (
            <li key={`${index} ${file.name}`} className="flex items-center gap-3 px-3 py-1.5">
              <FileText className="size-5 shrink-0 text-soft" />
              <div className="min-w-0 flex-1">
                <p className="truncate">{file.name}</p>
                <p className="text-sm text-soft">{fileSize(file.size)}</p>
              </div>
              <Button kind="text" icon={<X />} aria-label={`Bỏ tệp ${file.name}`} onClick={() => onChange(files.filter((item) => item !== file))} />
            </li>
          ))}
        </ul>
      )}
      <div className="flex min-h-[54px] items-center gap-3 px-3 py-1.5">
        <p className="min-w-0 flex-1 text-hint">{files.length > 0 ? `${files.length} tệp` : "Chưa chọn tệp"}</p>
        <Button {...field} onClick={() => input.current?.click()}>
          {files.length > 0 ? "Thêm tệp" : "Chọn tệp"}
        </Button>
      </div>
    </div>
  );
}

export function FileLink({ href, name }: { href: string; name: string }) {
  return (
    <a
      href={fileUrl(href)}
      download
      onClick={(event) => event.stopPropagation()}
      className="inline-flex max-w-full items-center gap-1.5 text-primary hover:underline"
    >
      <Download className="size-4 shrink-0" />
      <span className="truncate">{name}</span>
    </a>
  );
}
