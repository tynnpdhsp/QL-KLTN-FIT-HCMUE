import { X } from "lucide-react";
import { type ReactNode, useEffect, useRef } from "react";
import { useScrollLock } from "../hooks/useScrollLock";
import { Button } from "./Button";

interface Props {
  title: string;
  onClose: () => void;
  footer?: ReactNode;
  wide?: boolean;
  open?: boolean;
  children: ReactNode;
}

export function Modal({ title, onClose, footer, wide, open = true, children }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  useScrollLock(open);
  useEffect(() => {
    const element = dialog.current;
    if (open) {
      element?.showModal();
    }
    return () => element?.close();
  }, [open]);

  return (
    <dialog
      ref={dialog}
      aria-label={title}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      className={`m-auto max-h-[calc(100dvh-32px)] w-[calc(100vw-24px)] flex-col overflow-hidden rounded-panel bg-white text-ink shadow-float open:flex ${
        wide ? "max-w-[860px]" : "max-w-[640px]"
      }`}
    >
      <header className="flex items-start gap-3 px-5 pt-4 pb-3 sm:px-6">
        <h2 className="flex-1 pt-1 text-lg leading-snug font-semibold text-balance">{title}</h2>
        <Button kind="text" icon={<X />} aria-label="Đóng" onClick={onClose} />
      </header>
      <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 pb-5 sm:px-6">{children}</div>
      {footer && (
        <footer className="flex flex-wrap justify-end gap-3 border-t border-line-soft px-5 py-3.5 sm:px-6">{footer}</footer>
      )}
    </dialog>
  );
}
