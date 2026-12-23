import { type FormEvent, useState } from "react";
import type { FormDetail } from "../../model/form";
import { post } from "../../services/api";
import { Button } from "../Button";
import { confirm, toast } from "../feedback";
import { Field } from "../Field";
import { TextArea } from "../inputs";
import { Segmented } from "../Segmented";
import { SignaturePad } from "../SignaturePad";
import { Strip } from "../Strip";

const RESULTS = ["Đồng ý", "Không đồng ý"] as const;

function nextStep(form: FormDetail, agree: boolean): string {
  if (!agree) {
    return "Mẫu được trả về để người lập sửa và gửi lại.";
  }
  const next = form.levels.find((level) => level.state === "next");
  return next ? `Mẫu được chuyển tới ${next.name}.` : "Đây là cấp cuối. Mẫu sẽ hoàn thành.";
}

export function OpinionForm({ form, onDone }: { form: FormDetail; onDone: () => void }) {
  const [result, setResult] = useState<(typeof RESULTS)[number]>("Đồng ý");
  const [comment, setComment] = useState("");
  const [signature, setSignature] = useState<string | null>(null);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const agree = result === "Đồng ý";
  const commentError = agree || comment.trim() ? undefined : "Hãy nhập ý kiến khi không đồng ý.";
  const signatureError = signature ? undefined : "Hãy ký trước khi gửi.";

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (commentError || signatureError) {
      return;
    }
    if (!(await confirm({ title: `${result} với mẫu này?`, text: nextStep(form, agree), action: "Gửi ý kiến" }))) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      await post(`forms/${form.id}/approvals`, { agree, comment, signature });
      toast.ok("Đã gửi ý kiến.");
      onDone();
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <form noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
      {failure && <Strip tone="error">{failure}</Strip>}
      <div>
        <p className="mb-1.5">Kết quả</p>
        <div className="flex">
          <Segmented label="Kết quả" items={RESULTS.map((value) => ({ value, label: value }))} value={result} onChange={setResult} />
        </div>
      </div>
      <Field label="Ý kiến" hint={agree ? "Không bắt buộc khi đồng ý." : undefined} error={checked ? commentError : undefined}>
        <TextArea rows={3} value={comment} onChange={setComment} />
      </Field>
      <Field label="Chữ ký" error={checked ? signatureError : undefined}>
        <SignaturePad onChange={setSignature} />
      </Field>
      <div className="flex justify-end">
        <Button kind="primary" submit loading={sending}>
          Gửi ý kiến
        </Button>
      </div>
    </form>
  );
}
