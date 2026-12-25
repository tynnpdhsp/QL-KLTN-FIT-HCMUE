import { Plus, Trash2 } from "lucide-react";
import { useRef, useState } from "react";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { toast } from "../components/feedback";
import { Field } from "../components/Field";
import { FileInput, FileLink } from "../components/files";
import { FormAside } from "../components/forms/FormAside";
import { FormNotices } from "../components/forms/FormNotices";
import { FormSheet, Section } from "../components/forms/FormSheet";
import { RevisionPanel } from "../components/forms/RevisionPanel";
import { SignSection } from "../components/forms/SignSection";
import { WithdrawButton } from "../components/forms/WithdrawButton";
import { NumberInput, TextArea, TextInput } from "../components/inputs";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { FormPaper } from "../components/paper/FormPaper";
import { Strip } from "../components/Strip";
import { useLoad } from "../hooks/useLoad";
import { filePath, isEditable, subjectOf } from "../model/form";
import { CHANGES, FAILED, MAX_WEEKS, type OutlineForm, resubmitNote } from "../model/outline";
import { isWithin } from "../model/period";
import { get, post, put, upload } from "../services/api";
import { dateTime } from "../utils/format";

type FileKind = "docx" | "pdf";

interface Row {
  id: number;
  week: string;
  task: string;
  note: string;
}

interface EditorProps {
  form: OutlineForm;
  onChange: (form: OutlineForm) => void;
}

const isBlank = (row: Row) => !(row.week.trim() || row.task.trim() || row.note.trim());
const isWhole = (row: Row) => Boolean(row.week.trim() && row.task.trim());

function taskError(rows: Row[]): string | undefined {
  const used = rows.filter((row) => !isBlank(row));
  if (used.length === 0) {
    return "Hãy nhập ít nhất một công việc dự kiến.";
  }
  return used.every(isWhole) ? undefined : "Hãy nhập đủ tuần và công việc ở mỗi dòng.";
}

interface TasksProps {
  rows: Row[];
  onChange: (rows: Row[]) => void;
  onAdd: () => void;
  error?: string;
}

function Tasks({ rows, onChange, onAdd, error }: TasksProps) {
  const set = (id: number, part: Partial<Row>) => onChange(rows.map((row) => (row.id === id ? { ...row, ...part } : row)));
  const lacks = (row: Row, value: string) => Boolean(error) && !value.trim() && (!isBlank(row) || rows.every(isBlank));
  const columns = "sm:grid sm:grid-cols-[104px_minmax(0,3fr)_minmax(0,2fr)_40px] sm:gap-3";
  return (
    <div>
      <div className={`hidden pb-1.5 ${columns}`} aria-hidden="true">
        <span>Tuần</span>
        <span>Công việc dự kiến</span>
        <span>Ghi chú</span>
      </div>
      <ul className="space-y-3 max-sm:space-y-4">
        {rows.map((row, index) => (
          <li key={row.id} className={`items-start max-sm:space-y-2 max-sm:rounded-control max-sm:border max-sm:border-line-soft max-sm:p-3 ${columns}`}>
            <TextInput
              aria-label={`Tuần, dòng ${index + 1}`}
              aria-invalid={lacks(row, row.week)}
              placeholder="Tuần"
              maxLength={20}
              value={row.week}
              onChange={(week) => set(row.id, { week })}
            />
            <TextArea
              aria-label={`Công việc, dòng ${index + 1}`}
              aria-invalid={lacks(row, row.task)}
              placeholder="Công việc"
              rows={1}
              value={row.task}
              onChange={(task) => set(row.id, { task })}
            />
            <TextArea aria-label={`Ghi chú, dòng ${index + 1}`} placeholder="Ghi chú" rows={1} value={row.note} onChange={(note) => set(row.id, { note })} />
            <div className="flex justify-end">
              <Button
                kind="text"
                icon={<Trash2 />}
                aria-label={`Xóa dòng ${index + 1}`}
                title="Xóa dòng"
                disabled={rows.length === 1 && isBlank(row)}
                onClick={() => onChange(rows.filter((item) => item.id !== row.id))}
              />
            </div>
          </li>
        ))}
      </ul>
      {error && <p className="mt-1.5 text-[15px] text-danger">{error}</p>}
      <div className="mt-3">
        <Button icon={<Plus />} onClick={onAdd}>
          Thêm dòng
        </Button>
      </div>
    </div>
  );
}

function Editor({ form, onChange }: EditorProps) {
  const { content } = form;
  const count = useRef(content.tasks.length);
  const blank = (): Row => ({ id: count.current++, week: "", task: "", note: "" });
  const [weeks, setWeeks] = useState(content.weeks);
  const [rows, setRows] = useState<Row[]>(() =>
    content.tasks.length > 0 ? content.tasks.map((task, id) => ({ ...task, note: task.note ?? "", id })) : [blank()],
  );
  const [chosen, setChosen] = useState<{ kind: FileKind; file: File }>();
  const [refused, setRefused] = useState<Partial<Record<FileKind, string>>>({});
  const [checked, setChecked] = useState(false);

  const outOfRange = weeks !== null && !isWithin(weeks, 1, MAX_WEEKS) ? `Số tuần thực hiện phải từ 1 đến ${MAX_WEEKS}.` : undefined;
  const weeksMissing = checked && weeks === null ? "Hãy nhập số tuần thực hiện." : undefined;
  const rowsError = taskError(rows);
  const lecturer = form.supervisors[0]?.name;

  async function attach(kind: FileKind, file: File | null) {
    if (!file) {
      return;
    }
    setChosen({ kind, file });
    setRefused((current) => ({ ...current, [kind]: undefined }));
    try {
      onChange(await upload<OutlineForm>("outlines/mine/files", { [kind]: file }, "PUT"));
      toast.ok(`Đã lưu tệp .${kind}.`);
    } catch (reason) {
      setRefused((current) => ({ ...current, [kind]: (reason as Error).message }));
    } finally {
      setChosen(undefined);
    }
  }

  async function save() {
    const tasks = rows.map(({ week, task, note }) => ({ week, task, note: note.trim() || null }));
    onChange(await put<OutlineForm>("outlines/mine", { weeks, tasks }));
  }

  function fileField(kind: FileKind) {
    const saved = form.files.find((file) => file.key === kind);
    const missing = checked && !saved ? `Hãy tải lên tệp .${kind}.` : undefined;
    return (
      <Field label={`Tệp .${kind}`} hint={`Tối đa ${content.max_file_mb} MB.`} error={refused[kind] ?? missing}>
        <FileInput
          accept={`.${kind}`}
          file={chosen?.kind === kind ? chosen.file : null}
          onChange={(file) => void attach(kind, file)}
          current={saved && <FileLink href={filePath(form, saved)} name={saved.name} />}
        />
      </Field>
    );
  }

  return (
    <>
      <Section title="Nội dung đề cương">
        <div className="space-y-5">
          {fileField("docx")}
          {fileField("pdf")}
        </div>
      </Section>
      <Section title="Kế hoạch thực hiện">
        <div className="space-y-5">
          <Field label="Số tuần thực hiện" error={outOfRange ?? weeksMissing}>
            <div className="sm:max-w-60">
              <NumberInput value={weeks} onChange={setWeeks} />
            </div>
          </Field>
          <Tasks
            rows={rows}
            onChange={(next) => setRows(next.length > 0 ? next : [blank()])}
            onAdd={() => setRows([...rows, blank()])}
            error={checked ? rowsError : undefined}
          />
        </div>
      </Section>
      <SignSection
        subject={subjectOf(form)}
        action="Gửi đề cương"
        title="Gửi đề cương này?"
        text={`Đề cương được chuyển tới ${lecturer}. Bạn rút đề cương về để sửa được khi GVHD chính chưa cho ý kiến.`}
        done="Đã gửi đề cương."
        valid={content.docx && content.pdf && weeks !== null && !outOfRange && !rowsError}
        savable={!outOfRange}
        busy={Boolean(chosen)}
        onCheck={() => setChecked(true)}
        onSave={save}
        onSend={async (signature) => {
          onChange(await post<OutlineForm>("outlines/mine/submit", { signature }));
          window.scrollTo(0, 0);
        }}
      />
    </>
  );
}

function CouncilConclusion({ form }: { form: OutlineForm }) {
  const { conclusion, allow_resubmit } = form.content;
  if (!conclusion) {
    return null;
  }
  const failed = conclusion === FAILED;
  return (
    <Strip tone={failed ? "error" : conclusion === CHANGES ? "warn" : "ok"}>
      Hội đồng kết luận: {conclusion}.{failed && ` ${resubmitNote(allow_resubmit)}.`}
    </Strip>
  );
}

function waitingNote({ hearing, meets_at, place }: OutlineForm["content"]): string {
  const news = hearing > 1 ? "Đề cương nộp lại đang chờ hội đồng xét." : "Đề cương đã được BCN Khoa đồng ý và chờ hội đồng xét.";
  return meets_at ? `${news} Lịch họp: ${dateTime(meets_at)}, ${place}.` : news;
}

export function Outline() {
  const me = useMe();
  const loaded = useLoad(() => get<OutlineForm | null>("outlines/mine"), []);
  const [changed, setChanged] = useState<OutlineForm>();
  const form = changed ?? loaded.data;
  const note = me.period ? `Mẫu 2.1, năm học ${me.period.year}` : undefined;

  if (loaded.error || form === undefined) {
    return <PageState title="Đề cương" note={note} error={loaded.error} onRetry={loaded.reload} />;
  }
  const locked = Boolean(form?.content.deadline.locked);
  const open = form !== null && isEditable(form) && !locked;
  return (
    <>
      <PageHead title="Đề cương" note={note}>
        {form?.can_withdraw && (
          <WithdrawButton
            form={form}
            what="đề cương"
            effect="GVHD chính không còn thấy đề cương này."
            deadline={form.content.deadline}
            onDone={setChanged}
          />
        )}
      </PageHead>
      {form ? (
        <>
          <div className="mb-5 space-y-3 empty:hidden">
            <FormNotices
              form={form}
              late={isEditable(form) && locked && "Đã qua hạn nộp đề cương."}
              done={form.content.conclusion ? undefined : waitingNote(form.content)}
            />
            <CouncilConclusion form={form} />
          </div>
          <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
            {open ? (
              <FormSheet form={form}>
                <Editor key={form.status} form={form} onChange={setChanged} />
              </FormSheet>
            ) : (
              <div className="min-w-0 space-y-5">
                {form.content.revision && <RevisionPanel form={form} revision={form.content.revision} onDone={setChanged} />}
                <FormPaper form={form} />
              </div>
            )}
            <FormAside form={form} deadline={form.content.deadline} deadlineTitle="Hạn nộp đề cương" attached={!open} />
          </div>
        </>
      ) : (
        <Panel>
          <div className="flex flex-col items-center gap-4 py-8 text-center">
            <p className="text-balance text-soft">Bạn nộp đề cương sau khi phiếu đăng ký được BCN Khoa đồng ý.</p>
            <Button kind="primary" to="/registration">
              Xem phiếu đăng ký
            </Button>
          </div>
        </Panel>
      )}
    </>
  );
}
