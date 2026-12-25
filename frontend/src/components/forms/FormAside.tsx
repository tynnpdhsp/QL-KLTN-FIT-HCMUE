import type { ReactNode } from "react";
import { type FormDetail, isEditable } from "../../model/form";
import { deadlineStatus } from "../../model/status";
import { dateTime, daysLeft } from "../../utils/format";
import { Panel } from "../Panel";
import { Steps } from "../Steps";
import { StatusTag } from "../Tag";
import { Attachments } from "./Attachments";
import { Records } from "./Records";

interface Props {
  form: FormDetail;
  deadline?: { due_at: string | null; locked: boolean };
  deadlineTitle?: string;
  attached?: boolean;
  children?: ReactNode;
}

export function FormAside({ form, deadline, deadlineTitle, attached, children }: Props) {
  const attachments = attached && <Attachments form={form} />;
  return (
    <div className={`space-y-5 ${attached ? "" : "lg:sticky lg:top-24.5"}`}>
      {children}
      <Records form={form} />
      {children && attachments}
      {form.levels.length > 0 && (
        <Panel title="Các cấp xác nhận" extra={<StatusTag status={form.status} />}>
          <Steps steps={form.levels} />
        </Panel>
      )}
      {deadline && isEditable(form) && (
        <Panel title={deadlineTitle} extra={<StatusTag status={deadlineStatus(deadline)} />}>
          {deadline.due_at ? (
            <p className="tabular-nums">
              {dateTime(deadline.due_at)}
              <span className="block text-[15px] text-soft">{daysLeft(deadline.due_at)}</span>
            </p>
          ) : (
            <p className="text-soft">Khoa chưa đặt hạn.</p>
          )}
        </Panel>
      )}
      {!children && attachments}
    </div>
  );
}
