import { CircleCheck, CircleX } from "lucide-react";
import { type ReactNode, useEffect, useRef, useSyncExternalStore } from "react";
import { Button } from "./Button";
import { Modal } from "./Modal";

interface Toast {
  id: number;
  tone: "ok" | "error";
  text: string;
}

interface Question {
  title: string;
  text?: ReactNode;
  action: string;
  danger?: boolean;
}

interface State {
  toasts: Toast[];
  question: (Question & { answer: (agreed: boolean) => void }) | null;
}

const SECONDS = 5;
let state: State = { toasts: [], question: null };
let count = 0;
const listeners = new Set<() => void>();

function update(next: Partial<State>) {
  state = { ...state, ...next };
  listeners.forEach((listener) => listener());
}

function show(tone: Toast["tone"], text: string) {
  const id = ++count;
  update({ toasts: [...state.toasts, { id, tone, text }] });
  setTimeout(() => update({ toasts: state.toasts.filter((item) => item.id !== id) }), SECONDS * 1000);
}

export const toast = {
  ok: (text: string) => show("ok", text),
  error: (text: string) => show("error", text),
};

export function confirm(question: Question): Promise<boolean> {
  return new Promise((resolve) => {
    update({
      question: {
        ...question,
        answer: (agreed) => {
          update({ question: null });
          resolve(agreed);
        },
      },
    });
  });
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function Feedback() {
  const { toasts, question } = useSyncExternalStore(subscribe, () => state);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    box.current?.hidePopover();
    if (toasts.length > 0) {
      box.current?.showPopover();
    }
  }, [toasts]);

  return (
    <>
      {question && (
        <Modal
          title={question.title}
          onClose={() => question.answer(false)}
          footer={
            <>
              <Button onClick={() => question.answer(false)}>Đóng</Button>
              <Button kind={question.danger ? "danger" : "primary"} onClick={() => question.answer(true)}>
                {question.action}
              </Button>
            </>
          }
        >
          {question.text}
        </Modal>
      )}
      <div
        ref={box}
        popover="manual"
        aria-live="polite"
        className="pointer-events-none fixed inset-x-0 top-4 bottom-auto m-0 w-full flex-col items-center gap-2 bg-transparent px-4 pb-6 open:flex"
      >
        {toasts.map((item) => (
          <div key={item.id} className="flex max-w-full items-center gap-2.5 rounded-item bg-white px-4 py-2.5 text-ink shadow-float">
            {item.tone === "ok" ? (
              <CircleCheck className="size-5 shrink-0 text-[#16a34a]" />
            ) : (
              <CircleX className="size-5 shrink-0 text-danger" />
            )}
            {item.text}
          </div>
        ))}
      </div>
    </>
  );
}
