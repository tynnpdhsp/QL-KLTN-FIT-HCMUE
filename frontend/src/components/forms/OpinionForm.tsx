import { type Dispatch, type FormEvent, type SetStateAction, useState } from "react";
import { type FormDetail, isRegistration, type Opinion, overloadOf, subjectOf, waitingLevel } from "../../model/form";
import { isMinutes } from "../../model/outline";
import { post } from "../../services/api";
import { Button } from "../Button";
import { confirm, toast } from "../feedback";
import { Field } from "../Field";
import { TextArea } from "../inputs";
import { Segmented } from "../Segmented";
import { SignaturePad } from "../SignaturePad";
import { Strip } from "../Strip";
import { GuidingFields } from "./GuidingFields";

const RESULTS = ["Đồng ý", "Không đồng ý"] as const;

function nextStep(form: FormDetail, { agree, invited }: Opinion): string {
  const guided = isRegistration(form) && form.content.guiding !== null;
  const level = waitingLevel(form);
  if (!agree) {
    return guided && level === "GVHD phụ"
      ? "Phiếu trở lại GVHD chính. SV không phải gửi lại."
      : "Biểu mẫu được trả về để người lập sửa và gửi lại.";
  }
  if (invited) {
    return `Phiếu được chuyển tới ${invited.name} để cùng hướng dẫn.`;
  }
  const next = form.levels.find((item) => item.state === "next" && !(guided && item.name === "GVHD phụ"));
  return next ? `Biểu mẫu được chuyển tới ${next.name}.` : "Đây là cấp cuối. Biểu mẫu sẽ hoàn thành.";
}

function GuidingNotices({ form, opinion }: { form: FormDetail; opinion: Opinion }) {
  const guiding = isRegistration(form) ? form.content.guiding : null;
  if (!guiding) {
    return null;
  }
  const second = waitingLevel(form) === "GVHD phụ";
  const overload = opinion.agree && overloadOf(guiding, second || opinion.invited !== null);
  return (
    <>
      {second && <Strip>{form.supervisors[0]?.name} mời bạn làm người hướng dẫn thứ hai của SV này.</Strip>}
      {guiding.declined && (
        <Strip tone="warn">
          {guiding.declined.name} không nhận lời hướng dẫn cùng bạn: <span className="whitespace-pre-line">{guiding.declined.comment}</span>
        </Strip>
      )}
      {overload && <Strip tone="warn">{overload}</Strip>}
    </>
  );
}

function ReviewNotice({ form }: { form: FormDetail }) {
  const missing = isMinutes(form) ? (form.content.hearings.at(-1)?.missing ?? []) : [];
  if (missing.length === 0) {
    return null;
  }
  return (
    <Strip tone="warn">
      {missing.map((member) => member.name).join(", ")} chưa ký phiếu nhận xét. Bạn đồng ý biên bản thì phiếu nhận xét không ký được nữa.
    </Strip>
  );
}

interface Props {
  form: FormDetail;
  opinion: Opinion;
  onChange: Dispatch<SetStateAction<Opinion>>;
  onDone: () => void;
}

export function OpinionForm({ form, opinion, onChange, onDone }: Props) {
  const { agree, comment, signature, capable, invited } = opinion;
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const result = agree ? "Đồng ý" : "Không đồng ý";
  const inviting = agree && isRegistration(form) && waitingLevel(form) === "GVHD chính";
  const set = (part: Partial<Opinion>) => onChange((current) => ({ ...current, ...part }));
  const commentError = agree || comment.trim() ? undefined : "Hãy nhập ý kiến khi không đồng ý.";
  const signatureError = signature ? undefined : "Hãy ký trước khi gửi.";

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (commentError || signatureError) {
      return;
    }
    if (!(await confirm({ title: `${result} với biểu mẫu này?`, text: nextStep(form, opinion), action: "Gửi ý kiến" }))) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      await post(`forms/${form.id}/approvals`, { agree, comment, signature, capable, invited_id: invited?.id ?? null });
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
      <GuidingNotices form={form} opinion={opinion} />
      {agree && <ReviewNotice form={form} />}
      <div>
        <p className="mb-1.5">Kết quả</p>
        <div className="flex">
          <Segmented label="Kết quả" items={RESULTS.map((value) => ({ value, label: value }))} value={result} onChange={(value) => set({ agree: value === "Đồng ý" })} />
        </div>
      </div>
      {inviting && <GuidingFields opinion={opinion} onChange={set} />}
      <Field label="Ý kiến" hint={agree ? "Không bắt buộc khi đồng ý." : undefined} error={checked ? commentError : undefined}>
        <TextArea rows={3} value={comment} onChange={(value) => set({ comment: value })} />
      </Field>
      <Field label="Chữ ký" error={checked ? signatureError : undefined}>
        <SignaturePad subject={subjectOf(form)} onChange={(image) => set({ signature: image })} />
      </Field>
      <div className="flex justify-end">
        <Button kind="primary" submit loading={sending}>
          Gửi ý kiến
        </Button>
      </div>
    </form>
  );
}
