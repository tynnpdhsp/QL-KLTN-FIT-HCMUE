import { type FormEvent, type ReactNode, useId, useState } from "react";
import type { Report, RosterKind } from "../../model/account";
import { upload } from "../../services/api";
import { Button } from "../Button";
import { Field } from "../Field";
import { FileInput, FileLink } from "../files";
import { Modal } from "../Modal";
import { Strip } from "../Strip";
import { type Column, Table } from "../Table";

type Failure = Report["failed"][number];

const COLUMNS: Column<Failure>[] = [
  { title: "Dòng", width: "14%", render: (row) => <span className="tabular-nums">{row.row}</span> },
  { title: "Người trong tệp", width: "34%", render: (row) => row.person || "–" },
  { title: "Lý do", render: (row) => <span className="text-right sm:text-left">{row.reason}</span> },
];
const TEMPLATES: Record<RosterKind, string> = { student: "Danh_sach_SV.xlsx", lecturer: "Danh_sach_GV.xlsx" };

interface Props {
  title: string;
  action: string;
  path: string;
  kind: RosterKind;
  hint: string;
  done: (added: number) => string;
  onClose: () => void;
  onDone: () => void;
  children?: ReactNode;
}

function ReportView({ report, done }: { report: Report; done: string }) {
  return (
    <div className="space-y-4">
      <Strip tone={report.added > 0 ? "ok" : "warn"}>{done}</Strip>
      {report.failed.length > 0 && (
        <section>
          <h3 className="mb-2 font-semibold">{report.failed.length} dòng không thêm được</h3>
          <Table size={10} columns={COLUMNS} rows={report.failed} rowKey={(row) => row.row} empty="" />
        </section>
      )}
    </div>
  );
}

export function RosterUpload({ title, action, path, kind, hint, done, onClose, onDone, children }: Props) {
  const id = useId();
  const [file, setFile] = useState<File | null>(null);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [report, setReport] = useState<Report>();
  const [sending, setSending] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (!file) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      setReport(await upload<Report>(path, { file }));
      onDone();
    } catch (reason) {
      setFailure((reason as Error).message);
    } finally {
      setSending(false);
    }
  }

  function restart() {
    setReport(undefined);
    setFile(null);
    setChecked(false);
  }

  return (
    <Modal
      title={title}
      onClose={onClose}
      wide={Boolean(report?.failed.length)}
      footer={
        report ? (
          <>
            <Button onClick={restart}>Tải tệp khác</Button>
            <Button kind="primary" onClick={onClose}>
              Xong
            </Button>
          </>
        ) : (
          <>
            <Button onClick={onClose}>Đóng</Button>
            <Button kind="primary" submit form={id} loading={sending}>
              {action}
            </Button>
          </>
        )
      }
    >
      {report ? (
        <ReportView report={report} done={done(report.added)} />
      ) : (
        <form id={id} noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
          {failure && <Strip tone="error">{failure}</Strip>}
          {children}
          <p>
            Chép danh sách vào tệp mẫu rồi tải tệp lên.
            <span className="mt-1 block">
              <FileLink href={`users/template?kind=${kind}`} name={TEMPLATES[kind]} />
            </span>
          </p>
          <Field label="Tệp danh sách" hint={hint} error={checked && !file ? "Hãy chọn tệp danh sách." : undefined}>
            <FileInput accept=".xlsx" file={file} onChange={setFile} />
          </Field>
        </form>
      )}
    </Modal>
  );
}
