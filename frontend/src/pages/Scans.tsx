import { type FormEvent, useId, useState } from "react";
import { Button } from "../components/Button";
import { FactStrip } from "../components/FactStrip";
import { toast } from "../components/feedback";
import { Field } from "../components/Field";
import { FileInput, FileLink } from "../components/files";
import { NumberInput, Select } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Strip } from "../components/Strip";
import { Cell, type Column, Table } from "../components/Table";
import { Tabs } from "../components/Tabs";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { isWithin, type Round, roundName } from "../model/period";
import { filePath, MAX_DUPLICATE, scanStatus, type ScanStatus, type ThesisRow } from "../model/thesis";
import { type ApiError, get, upload } from "../services/api";
import { dateTime } from "../utils/format";

function refusalFor(thesis: ThesisRow, ended: boolean): string | undefined {
  if (ended) {
    return "Đợt khóa luận đã kết thúc nên không sửa được.";
  }
  if (thesis.has_council) {
    return "Khóa luận đã có hội đồng chấm nên không quét lại được.";
  }
  return thesis.outdated ? "SV đã chuyển sang đợt báo cáo 2 nên không quét bản của đợt 1 nữa." : undefined;
}

const FILTERS: ScanStatus[] = ["Chưa quét", "Chưa đạt", "Đạt"];

const COLUMNS: Column<ThesisRow>[] = [
  { title: "SV", width: "22%", render: (row) => <Cell title={row.student.name} note={row.student.code} /> },
  { title: "Đề tài", render: (row) => <span className="text-right sm:text-left">{row.topic}</span> },
  { title: "Ngày nộp", align: "center", width: "17%", render: (row) => <span className="tabular-nums">{dateTime(row.submitted_at)}</span> },
  { title: "Kết quả", align: "center", width: "13%", render: (row) => <StatusTag status={scanStatus(row)} /> },
  { title: "Tỷ lệ", align: "center", width: "10%", render: (row) => <span className="tabular-nums">{row.scan ? `${row.scan.percent}%` : "–"}</span> },
];

interface ScanProps {
  thesis: ThesisRow;
  ended: boolean;
  onClose: () => void;
  onDone: () => void;
}

function ThesisFacts({ thesis }: { thesis: ThesisRow }) {
  return (
    <FactStrip
      items={[
        { label: "SV", value: `${thesis.student.name}, ${thesis.student.code}` },
        { label: "Ngày nộp", value: dateTime(thesis.submitted_at) },
        { label: "Đề tài", value: thesis.topic, wide: true },
        { label: "Tệp .docx", value: <FileLink href={filePath(thesis, "docx")} name="Khóa luận .docx" /> },
        { label: "Tệp .pdf", value: <FileLink href={filePath(thesis, "pdf")} name="Khóa luận .pdf" /> },
        ...(thesis.scan
          ? [
              { label: "Tỷ lệ trùng lặp", value: `${thesis.scan.percent}%` },
              { label: "Kết quả", value: <StatusTag status={thesis.scan.result} /> },
              { label: "Tệp kết quả", value: <FileLink href={filePath(thesis, "scan")} name="Kết quả quét" />, wide: true },
            ]
          : []),
      ]}
    />
  );
}

function ScanForm({ thesis, ended, onClose, onDone }: ScanProps) {
  const id = useId();
  const [file, setFile] = useState<File | null>(null);
  const [percent, setPercent] = useState<number | null>(null);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const valid = isWithin(percent, 0, 100);
  const closed = refusalFor(thesis, ended);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (!file || !valid) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      await upload(`theses/${thesis.id}/scan`, { file, percent: String(percent), submitted_at: thesis.submitted_at });
      toast.ok("Đã lưu kết quả quét.");
      onDone();
      onClose();
    } catch (reason) {
      const { message, status } = reason as ApiError;
      if (status === 409) {
        toast.error(message);
        onDone();
        onClose();
        return;
      }
      setFailure(message);
      setSending(false);
    }
  }

  return (
    <Modal
      title="Kết quả quét"
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          {!closed && (
            <Button kind="primary" submit form={id} loading={sending}>
              Lưu kết quả
            </Button>
          )}
        </>
      }
    >
      <ThesisFacts thesis={thesis} />
      <div className="mt-5 border-t border-line-soft pt-5">
        {closed ? (
          <Strip>{closed}</Strip>
        ) : (
          <form id={id} noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
            {failure && <Strip tone="error">{failure}</Strip>}
            <Field label={thesis.scan ? "Tệp kết quả mới" : "Tệp kết quả"} hint="Tệp .pdf." error={checked && !file ? "Hãy chọn tệp kết quả quét." : undefined}>
              <FileInput accept=".pdf" file={file} onChange={setFile} />
            </Field>
            <Field
              label="Tỷ lệ trùng lặp (%)"
              hint={valid ? `Kết quả: ${percent <= MAX_DUPLICATE ? "Đạt" : "Chưa đạt"}` : undefined}
              error={checked && !valid ? "Tỷ lệ trùng lặp phải là số nguyên từ 0 đến 100." : undefined}
            >
              <NumberInput value={percent} onChange={setPercent} />
            </Field>
          </form>
        )}
      </div>
    </Modal>
  );
}

export function Scans() {
  const rounds = useLoad(() => get<Round[]>("periods/rounds"), []);
  const [chosen, setChosen] = useState<number | null>(null);
  const round = rounds.data?.find((item) => item.id === chosen) ?? rounds.data?.[0];
  const theses = useLoad(async () => (round ? get<ThesisRow[]>(`theses?round_id=${round.id}`) : []), [round?.id]);
  const [filter, setFilter] = useState<ScanStatus>("Chưa quét");
  const [opened, setOpened] = useState<ThesisRow>();
  const pick = (status: ScanStatus) => (theses.data ?? []).filter((item) => scanStatus(item) === status);
  const error = rounds.error ?? theses.error;

  function reload() {
    rounds.reload();
    theses.reload();
  }

  return (
    <>
      <PageHead title="Kết quả quét">
        {round && (
          <div className="w-full sm:w-72">
            <Select
              label="Đợt báo cáo"
              options={(rounds.data ?? []).map((item) => ({ value: item.id, label: roundName(item) }))}
              value={round.id}
              onChange={setChosen}
            />
          </div>
        )}
      </PageHead>
      <Panel
        extra={
          <Tabs
            label="Kết quả"
            items={FILTERS.map((value) => ({ value, label: value, count: theses.data && pick(value).length }))}
            value={filter}
            onChange={setFilter}
          />
        }
        flush
      >
        {error ? (
          <LoadError message={error} onRetry={reload} />
        ) : (
          <Table
            key={`${round?.id} ${filter}`}
            columns={COLUMNS}
            rows={pick(filter)}
            loading={rounds.loading || theses.loading}
            empty="Không có khóa luận nào ở trạng thái này"
            onOpen={setOpened}
          />
        )}
      </Panel>
      {round && opened && <ScanForm thesis={opened} ended={round.ended} onClose={() => setOpened(undefined)} onDone={theses.reload} />}
    </>
  );
}
