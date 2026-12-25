import { useState } from "react";
import { Button } from "../Button";
import { confirm, toast } from "../feedback";
import { Field } from "../Field";
import { SignaturePad } from "../SignaturePad";
import { Strip } from "../Strip";
import { Section } from "./FormSheet";

interface Props {
  subject: string;
  action: string;
  title: string;
  text: string;
  done: string;
  valid: boolean;
  savable?: boolean;
  busy?: boolean;
  onCheck: () => void;
  onSave?: () => Promise<void>;
  onSend: (signature: string) => Promise<void>;
}

function showFirstError() {
  requestAnimationFrame(() => document.querySelector("main [aria-invalid=true]")?.scrollIntoView({ block: "center" }));
}

export function SignSection({ subject, action, title, text, done, valid, savable = true, busy, onCheck, onSave, onSend }: Props) {
  const [signature, setSignature] = useState<string | null>(null);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [running, setRunning] = useState<"save" | "send">();

  async function run(kind: "save" | "send", work: () => Promise<void>, message: string) {
    setRunning(kind);
    setFailure(undefined);
    try {
      await work();
      toast.ok(message);
    } catch (reason) {
      setFailure((reason as Error).message);
    } finally {
      setRunning(undefined);
    }
  }

  async function save() {
    if (!onSave) {
      return;
    }
    if (!savable) {
      showFirstError();
      return;
    }
    await run("save", onSave, "Đã lưu nháp.");
  }

  async function send() {
    setChecked(true);
    onCheck();
    if (!valid || !signature) {
      showFirstError();
      return;
    }
    if (await confirm({ title, text, action })) {
      await run("send", () => (onSave?.() ?? Promise.resolve()).then(() => onSend(signature)), done);
    }
  }

  return (
    <Section title="Chữ ký">
      <div className="space-y-5">
        {failure && <Strip tone="error">{failure}</Strip>}
        <Field label="Chữ ký của bạn" error={checked && !signature ? "Hãy ký trước khi gửi." : undefined}>
          <SignaturePad subject={subject} onChange={setSignature} />
        </Field>
        <div className="flex flex-wrap justify-end gap-3">
          {onSave && (
            <Button loading={running === "save"} disabled={busy || Boolean(running)} onClick={() => void save()}>
              Lưu nháp
            </Button>
          )}
          <Button kind="primary" loading={running === "send"} disabled={busy || Boolean(running)} onClick={() => void send()}>
            {action}
          </Button>
        </div>
      </div>
    </Section>
  );
}
