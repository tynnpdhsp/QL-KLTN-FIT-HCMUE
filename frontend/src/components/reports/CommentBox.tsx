import { type FormEvent, useState } from "react";
import { useMe } from "../../app/session";
import type { ProgressReport, StudentProgress } from "../../model/progress";
import { put } from "../../services/api";
import { Button } from "../Button";
import { toast } from "../feedback";
import { Field } from "../Field";
import { TextArea } from "../inputs";

interface Props {
  report: ProgressReport;
  onDone: (progress: StudentProgress) => void;
}

export function CommentBox({ report, onDone }: Props) {
  const me = useMe();
  const own = report.comments.find((item) => item.lecturer_id === me.id)?.text;
  const [text, setText] = useState<string>();
  const [checked, setChecked] = useState(false);
  const [sending, setSending] = useState(false);

  function close() {
    setText(undefined);
    setChecked(false);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (!text?.trim()) {
      return;
    }
    setSending(true);
    try {
      onDone(await put<StudentProgress>(`progress/reports/${report.id}/comment`, { comment: text }));
      toast.ok("Đã lưu góp ý.");
      close();
    } catch (reason) {
      toast.error((reason as Error).message);
    } finally {
      setSending(false);
    }
  }

  if (text === undefined) {
    return <Button onClick={() => setText(own ?? "")}>{own ? "Sửa góp ý" : "Góp ý"}</Button>;
  }
  return (
    <form noValidate className="space-y-3" onSubmit={(event) => void submit(event)}>
      <Field label="Góp ý của bạn" hint="SV nhận góp ý này qua email." error={checked && !text.trim() ? "Hãy nhập góp ý." : undefined}>
        <TextArea autoFocus rows={3} value={text} onChange={setText} />
      </Field>
      <div className="flex justify-end gap-3">
        <Button onClick={close}>Hủy</Button>
        <Button kind="primary" submit loading={sending}>
          Lưu góp ý
        </Button>
      </div>
    </form>
  );
}
