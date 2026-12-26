import { type FormEvent, useId, useState } from "react";
import { doneText, FILE_KINDS, filesError, MAX_FILES, percentOf, type StudentProgress, weekOf } from "../../model/progress";
import { upload } from "../../services/api";
import { showFirstError } from "../../utils/errors";
import { Button } from "../Button";
import { Failure } from "../Failure";
import { confirm, toast } from "../feedback";
import { Field } from "../Field";
import { FilesInput } from "../files";
import { TextArea } from "../inputs";
import { Modal } from "../Modal";
import { Strip } from "../Strip";
import { PercentBar } from "./PercentBar";

export interface ReportDraft {
  work_done: string;
  problems: string;
  task_ids: number[];
  files: File[];
}

interface Props {
  progress: StudentProgress;
  draft: ReportDraft;
  onChange: (draft: ReportDraft) => void;
  onClose: () => void;
  onDone: (progress: StudentProgress) => void;
}

function TaskChecks({ progress, draft, onChange }: Pick<Props, "progress" | "draft" | "onChange">) {
  const { plan } = progress;
  const percent = percentOf(draft.task_ids.length, plan.length);
  if (percent === null) {
    return <Strip>Đề cương của bạn chưa được BCN Khoa đồng ý nên chưa có kế hoạch để đánh dấu. Báo cáo này không ghi phần trăm tiến độ.</Strip>;
  }

  function toggle(id: number) {
    const others = draft.task_ids.filter((item) => item !== id);
    onChange({ ...draft, task_ids: others.length < draft.task_ids.length ? others : [...others, id] });
  }

  return (
    <fieldset>
      <legend className="mb-1.5 font-medium">Công việc đã xong tới nay</legend>
      <ul className="divide-y divide-line-soft rounded-control border border-line">
        {plan.map((task) => (
          <li key={task.id}>
            <label className="flex cursor-pointer items-start gap-3 px-3.5 py-2.5 hover:bg-head">
              <input
                type="checkbox"
                className="mt-1 size-4 shrink-0 accent-primary"
                checked={draft.task_ids.includes(task.id)}
                onChange={() => toggle(task.id)}
              />
              <span className="grid min-w-0 flex-1 gap-x-4 sm:grid-cols-[6.5rem_1fr]">
                <span className="text-soft">{weekOf(task)}</span>
                <span className="whitespace-pre-line">{task.task}</span>
              </span>
            </label>
          </li>
        ))}
      </ul>
      <div className="mt-3 grid items-center gap-x-4 gap-y-1.5 sm:grid-cols-[auto_1fr]">
        <p>
          Tiến độ <span className="font-semibold tabular-nums">{percent}%</span>, {doneText(draft.task_ids.length, plan.length)}
        </p>
        <PercentBar percent={percent} />
      </div>
    </fieldset>
  );
}

export function ReportForm({ progress, draft, onChange, onClose, onDone }: Props) {
  const id = useId();
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const refused = filesError(draft.files, progress.max_file_mb);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setChecked(true);
    if (!draft.work_done.trim() || refused) {
      showFirstError(event.currentTarget);
      return;
    }
    const text = "GVHD, Bộ môn và BCN Khoa xem được báo cáo này. Báo cáo đã gửi thì không sửa được.";
    if (!(await confirm({ title: "Gửi báo cáo tiến độ?", text, action: "Gửi báo cáo" }))) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      onDone(await upload<StudentProgress>("progress/mine", { ...draft, task_ids: draft.task_ids.map(String) }));
      toast.ok("Đã gửi báo cáo tiến độ.");
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title="Báo cáo tiến độ"
      onClose={onClose}
      wide
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" submit form={id} loading={sending}>
            Gửi báo cáo
          </Button>
        </>
      }
    >
      <form id={id} noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
        {failure && <Failure text={failure} />}
        <Field label="Nội dung đã làm" error={checked && !draft.work_done.trim() ? "Hãy nhập nội dung đã làm." : undefined}>
          <TextArea rows={4} value={draft.work_done} onChange={(work_done) => onChange({ ...draft, work_done })} />
        </Field>
        <Field label="Vấn đề gặp phải" hint="Không bắt buộc.">
          <TextArea rows={2} value={draft.problems} onChange={(problems) => onChange({ ...draft, problems })} />
        </Field>
        <TaskChecks progress={progress} draft={draft} onChange={onChange} />
        <Field
          label="Tệp đính kèm"
          hint={`Không bắt buộc. Tối đa ${MAX_FILES} tệp .docx, .pdf, .pptx, .xlsx, .zip hoặc ảnh, mỗi tệp không quá ${progress.max_file_mb} MB.`}
          error={refused}
        >
          <FilesInput accept={FILE_KINDS.join(",")} files={draft.files} onChange={(files) => onChange({ ...draft, files })} />
        </Field>
      </form>
    </Modal>
  );
}
