import { useState } from "react";
import { filePath } from "../../model/form";
import type { OutlineForm, Revision } from "../../model/outline";
import { deadlineStatus } from "../../model/status";
import { upload } from "../../services/api";
import { dateTime, daysLeft } from "../../utils/format";
import { Button } from "../Button";
import { Failure } from "../Failure";
import { confirm, toast } from "../feedback";
import { Field } from "../Field";
import { FileInput, FileLink } from "../files";
import { Panel } from "../Panel";
import { StatusTag } from "../Tag";

type Kind = "docx" | "pdf";
const KINDS: Kind[] = ["docx", "pdf"];

interface Props {
  form: OutlineForm;
  revision: Revision;
  onDone: (form: OutlineForm) => void;
}

function introOf({ again, sent }: Revision): string {
  if (again) {
    return sent
      ? "Bạn đã nộp lại đề cương. Bạn thay được bản khác cho tới khi hội đồng bắt đầu xét."
      : "Tải lên đề cương đã sửa. Đề cương về lại hội đồng đã xét, không qua các cấp xác nhận nữa.";
  }
  return sent
    ? "Bạn đã nộp bản đã chỉnh sửa. Trong hạn, bạn nộp lại bản khác được."
    : "Tải lên đề cương đã sửa theo góp ý của hội đồng. Bản này không qua các cấp xác nhận nữa, GVHD xem được ngay.";
}

export function RevisionPanel({ form, revision, onDone }: Props) {
  const { again, sent, refusal, deadline } = revision;
  const [files, setFiles] = useState<Partial<Record<Kind, File | null>>>({});
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const action = again ? "Nộp lại đề cương" : "Nộp bản đã chỉnh sửa";

  async function submit() {
    setChecked(true);
    const { docx, pdf } = files;
    if (!docx || !pdf) {
      return;
    }
    const text = again ? "Thành viên hội đồng nhận xét lại và Thư ký lập biên bản mới." : "Bản này thay cho bản đã chỉnh sửa nộp trước đó, nếu có.";
    if (!(await confirm({ title: `${action}?`, text, action }))) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      const saved = await upload<OutlineForm>("outlines/mine/revision", { docx, pdf }, "PUT");
      toast.ok(again ? "Đã nộp lại đề cương." : "Đã nộp bản đã chỉnh sửa.");
      setFiles({});
      setChecked(false);
      onDone(saved);
    } catch (reason) {
      setFailure((reason as Error).message);
    } finally {
      setSending(false);
    }
  }

  function saved(kind: Kind) {
    const prefix = again ? `hearing_${form.content.hearing}` : "revised";
    const file = sent && form.files.find((item) => item.key === `${prefix}_${kind}`);
    return file ? <FileLink href={filePath(form, file)} name={file.name} /> : undefined;
  }

  return (
    <Panel title={again ? "Nộp lại đề cương" : "Đề cương đã chỉnh sửa"} extra={<StatusTag status={deadlineStatus(deadline)} />}>
      <div className="space-y-5">
        {failure && <Failure text={failure} />}
        <p className="text-pretty">
          {refusal ?? introOf(revision)}
          {deadline.due_at && !deadline.locked && (
            <span className="block text-soft">
              Hạn nộp {dateTime(deadline.due_at)}, {daysLeft(deadline.due_at)}.
            </span>
          )}
        </p>
        {refusal
          ? sent && (
              <div className="flex flex-wrap gap-x-5 gap-y-1">
                {KINDS.map((kind) => (
                  <span key={kind}>{saved(kind)}</span>
                ))}
              </div>
            )
          : KINDS.map((kind) => (
              <Field
                key={kind}
                label={`Tệp .${kind}`}
                hint={`Tối đa ${form.content.max_file_mb} MB.`}
                error={checked && !files[kind] ? `Hãy chọn tệp .${kind}.` : undefined}
              >
                <FileInput accept={`.${kind}`} file={files[kind] ?? null} current={saved(kind)} onChange={(file) => setFiles({ ...files, [kind]: file })} />
              </Field>
            ))}
        {!refusal && (
          <div className="flex justify-end">
            <Button kind="primary" loading={sending} onClick={() => void submit()}>
              {action}
            </Button>
          </div>
        )}
      </div>
    </Panel>
  );
}
