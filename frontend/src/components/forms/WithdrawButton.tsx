import { Undo2 } from "lucide-react";
import { useState } from "react";
import type { FormDetail } from "../../model/form";
import { post } from "../../services/api";
import { dateTime } from "../../utils/format";
import { Button } from "../Button";
import { confirm, toast } from "../feedback";

interface Props<Form> {
  form: Form;
  what: string;
  effect: string;
  deadline: { due_at: string | null };
  onDone: (form: Form) => void;
}

export function WithdrawButton<Form extends FormDetail>({ form, what, effect, deadline, onDone }: Props<Form>) {
  const [sending, setSending] = useState(false);

  async function withdraw() {
    const last = deadline.due_at ? ` Bạn sửa rồi gửi lại trước ${dateTime(deadline.due_at)}.` : "";
    if (!(await confirm({ title: `Rút ${what} về để sửa?`, text: effect + last, action: `Rút ${what} về` }))) {
      return;
    }
    setSending(true);
    try {
      const withdrawn = await post<Form>(`forms/${form.id}/withdraw`);
      toast.ok(`Đã rút ${what} về.`);
      onDone(withdrawn);
    } catch (reason) {
      toast.error((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Button icon={<Undo2 />} loading={sending} onClick={() => void withdraw()}>
      Rút {what} về
    </Button>
  );
}
