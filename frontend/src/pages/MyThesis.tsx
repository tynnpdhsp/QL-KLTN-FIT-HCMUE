import { type FormEvent, useState } from "react";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { type Fact, FactStrip } from "../components/FactStrip";
import { confirm, toast } from "../components/feedback";
import { Field } from "../components/Field";
import { FileInput, FileLink } from "../components/files";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { Strip } from "../components/Strip";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { deadlineStatus } from "../model/status";
import { filePath, type MyThesis as Thesis, type ThesisState } from "../model/thesis";
import { get, upload } from "../services/api";
import { dateTime } from "../utils/format";

function submittedFiles(thesis: Thesis): Fact[] {
  return [
    { label: "Tệp .docx", value: <FileLink href={filePath(thesis, "docx")} name="Khóa luận .docx" /> },
    { label: "Tệp .pdf", value: <FileLink href={filePath(thesis, "pdf")} name="Khóa luận .pdf" /> },
  ];
}

function scanFacts(thesis: Thesis): Fact[] {
  if (!thesis.scan) {
    return [];
  }
  return [
    { label: "Tỷ lệ trùng lặp", value: `${thesis.scan.percent}%` },
    { label: "Kết quả", value: <StatusTag status={thesis.scan.result} /> },
    { label: "Tệp kết quả", value: <FileLink href={filePath(thesis, "scan")} name="Kết quả quét" />, wide: true },
  ];
}

interface SubmitProps {
  state: ThesisState;
  onSent: () => void;
}

function SubmitForm({ state, onSent }: SubmitProps) {
  const [docx, setDocx] = useState<File | null>(null);
  const [pdf, setPdf] = useState<File | null>(null);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const { thesis, max_file_mb } = state;
  const missing = checked && !(docx && pdf) ? "Hãy chọn đủ tệp .docx và tệp .pdf." : undefined;

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (!docx || !pdf) {
      return;
    }
    const text = "Bản mới sẽ thay bản đã nộp và cần quét lại.";
    if (thesis && !(await confirm({ title: "Nộp lại khóa luận?", text, action: "Nộp lại" }))) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      await upload("theses/mine", { docx, pdf });
      toast.ok(thesis ? "Đã nộp lại khóa luận." : "Đã nộp khóa luận.");
      setDocx(null);
      setPdf(null);
      setChecked(false);
    } catch (reason) {
      setFailure((reason as Error).message);
    } finally {
      setSending(false);
      onSent();
    }
  }

  return (
    <form noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
      {failure && <Strip tone="error">{failure}</Strip>}
      <Field label="Tệp .docx" hint={`Tối đa ${max_file_mb} MB.`} error={docx ? undefined : missing}>
        <FileInput
          accept=".docx"
          file={docx}
          onChange={setDocx}
          current={thesis && <FileLink href={filePath(thesis, "docx")} name="Bản đã nộp" />}
        />
      </Field>
      <Field label="Tệp .pdf" hint={`Tối đa ${max_file_mb} MB.`} error={pdf ? undefined : missing}>
        <FileInput
          accept=".pdf"
          file={pdf}
          onChange={setPdf}
          current={thesis && <FileLink href={filePath(thesis, "pdf")} name="Bản đã nộp" />}
        />
      </Field>
      <div className="flex justify-end">
        <Button kind="primary" submit loading={sending}>
          {thesis ? "Nộp lại" : "Nộp khóa luận"}
        </Button>
      </div>
    </form>
  );
}

function SubmitPanel(props: SubmitProps) {
  const { round, deadline, thesis } = props.state;
  if (!deadline) {
    return null;
  }
  const closed = thesis?.has_council
    ? "Khóa luận đã có hội đồng chấm nên không nộp lại được."
    : deadline.locked && "Đã qua hạn nộp khóa luận.";
  const extendable = deadline.locked && round === 1 && !thesis?.has_council && thesis?.scan?.result !== "Đạt";
  return (
    <Panel title={`Nộp khóa luận, đợt báo cáo ${round}`}>
      <div className="space-y-5">
        <FactStrip
          items={[
            { label: "Hạn nộp", value: dateTime(deadline.due_at) },
            { label: "Trạng thái", value: <StatusTag status={deadlineStatus(deadline)} /> },
            { label: "Ngày nộp gần nhất", value: dateTime(thesis?.submitted_at), wide: true },
            ...(closed && thesis ? submittedFiles(thesis) : []),
          ]}
        />
        {closed ? <Strip tone={thesis?.has_council ? "info" : "warn"}>{closed}</Strip> : <SubmitForm {...props} />}
        {extendable && (
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p>Đơn gia hạn được đồng ý thì bạn nộp khóa luận ở đợt báo cáo 2.</p>
            <Button kind="primary" to="/extension">
              Mở đơn gia hạn
            </Button>
          </div>
        )}
      </div>
    </Panel>
  );
}

export function MyThesis() {
  const me = useMe();
  const loaded = useLoad(() => get<ThesisState>("theses/mine"), []);
  const state = loaded.data;
  const note = me.period ? `Năm học ${me.period.year}` : undefined;

  if (loaded.error || !state) {
    return <PageState title="Khóa luận" note={note} error={loaded.error} onRetry={loaded.reload} />;
  }
  return (
    <>
      <PageHead title="Khóa luận" note={note} />
      {state.round === null ? (
        <Strip>Bạn nộp khóa luận sau khi đề cương được hội đồng thông qua.</Strip>
      ) : (
        <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
          <SubmitPanel state={state} onSent={loaded.reload} />
          <div className="space-y-5">
            <Panel title="Kết quả quét">
              {state.thesis?.scan ? (
                <FactStrip items={scanFacts(state.thesis)} />
              ) : (
                <p className="text-soft">Khóa luận chưa có kết quả quét.</p>
              )}
            </Panel>
            {state.earlier.map((thesis) => (
              <Panel key={thesis.id} title="Đợt báo cáo 1">
                <FactStrip
                  items={[{ label: "Ngày nộp", value: dateTime(thesis.submitted_at), wide: true }, ...submittedFiles(thesis), ...scanFacts(thesis)]}
                />
              </Panel>
            ))}
          </div>
        </div>
      )}
    </>
  );
}
