import { type Dispatch, type FormEvent, type SetStateAction, useState } from "react";
import type { FormDetail, Opinion } from "../../model/form";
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

interface Props {
  form: FormDetail;
  opinion: Opinion;
  onChange: Dispatch<SetStateAction<Opinion>>;
  onDone: () => void;
}

export function OpinionForm({ form, opinion, onChange, onDone }: Props) {
  const { agree, comment, signature } = opinion;
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const result = agree ? "Đồng ý" : "Không đồng ý";
  const set = (part: Partial<Opinion>) => onChange((current) => ({ ...current, ...part }));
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
          <Segmented label="Kết quả" items={RESULTS.map((value) => ({ value, label: value }))} value={result} onChange={(value) => set({ agree: value === "Đồng ý" })} />
        </div>
      </div>
      <Field label="Ý kiến" hint={agree ? "Không bắt buộc khi đồng ý." : undefined} error={checked ? commentError : undefined}>
        <TextArea rows={3} value={comment} onChange={(value) => set({ comment: value })} />
      </Field>
      <Field label="Chữ ký" error={checked ? signatureError : undefined}>
        <SignaturePad onChange={(image) => set({ signature: image })} />
      </Field>
      <div className="flex justify-end">
        <Button kind="primary" submit loading={sending}>
          Gửi ý kiến
        </Button>
      </div>
    </form>
  );
}
