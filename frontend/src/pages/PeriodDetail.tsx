import { type FormEvent, type ReactNode, useId, useState } from "react";
import { useParams } from "react-router";
import { Button } from "../components/Button";
import { FactStrip } from "../components/FactStrip";
import { toast } from "../components/feedback";
import { Field } from "../components/Field";
import { DateTimeInput, NumberInput } from "../components/inputs";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { EnrolledStudents } from "../components/periods/EnrolledStudents";
import { Strip } from "../components/Strip";
import { Cell, type Column, Table } from "../components/Table";
import { Tabs } from "../components/Tabs";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import type { EnrolledStudent } from "../model/account";
import { type Deadline, endsPeriod, isWithin, type Period } from "../model/period";
import { deadlineStatus } from "../model/status";
import { get, put } from "../services/api";
import { date, dateTime } from "../utils/format";

const COLUMNS: Column<Deadline>[] = [
  { title: "Lần nộp", render: (row) => <Cell title={row.name} note={row.round && `Đợt báo cáo ${row.round}`} /> },
  { title: "Hạn nộp", align: "center", width: "32%", render: (row) => <span className="tabular-nums">{dateTime(row.due_at) || "–"}</span> },
  { title: "Trạng thái", align: "center", width: "24%", render: (row) => <StatusTag status={deadlineStatus(row)} /> },
];

async function readPeriod(id: number): Promise<Period> {
  const period = (await get<Period[]>("periods")).find((item) => item.id === id);
  if (!period) {
    throw new Error("Không tìm thấy đợt khóa luận.");
  }
  return period;
}

interface SettingsProps {
  title: string;
  valid: boolean;
  save: () => Promise<unknown>;
  done: string;
  onDone: () => void;
  children: (checked: boolean) => ReactNode;
}

function Settings({ title, valid, save, done, onDone, children }: SettingsProps) {
  const [checked, setChecked] = useState(false);
  const [sending, setSending] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (!valid) {
      return;
    }
    setSending(true);
    try {
      await save();
      toast.ok(done);
      onDone();
    } catch (reason) {
      toast.error((reason as Error).message);
    } finally {
      setSending(false);
    }
  }

  return (
    <Panel title={title}>
      <form noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
        {children(checked)}
        <div className="flex justify-end">
          <Button kind="primary" submit loading={sending}>
            Lưu
          </Button>
        </div>
      </form>
    </Panel>
  );
}

interface PanelProps {
  period: Period;
  onDone: () => void;
}

function Parameters({ period, onDone }: PanelProps) {
  const [days, setDays] = useState(period.remind_days);
  const [size, setSize] = useState(period.max_file_mb);
  const daysError = isWithin(days, 1, 30) ? undefined : "Số ngày nhắc phải từ 1 đến 30.";
  const sizeError = isWithin(size, 1, 100) ? undefined : "Dung lượng tệp phải từ 1 đến 100 MB.";

  return (
    <Settings
      title="Thông số"
      valid={!daysError && !sizeError}
      save={() => put(`periods/${period.id}/parameters`, { remind_days: days, max_file_mb: size })}
      done="Đã lưu thông số."
      onDone={onDone}
    >
      {(checked) => (
        <>
          <Field label="Số ngày nhắc trước hạn" error={checked ? daysError : undefined}>
            <NumberInput value={days} onChange={setDays} />
          </Field>
          <Field label="Dung lượng tệp tối đa (MB)" error={checked ? sizeError : undefined}>
            <NumberInput value={size} onChange={setSize} />
          </Field>
        </>
      )}
    </Settings>
  );
}

function Extension({ period, onDone }: PanelProps) {
  const [months, setMonths] = useState(period.extension_months);
  const [until, setUntil] = useState(period.extension_until);
  const monthsError = isWithin(months, 1, 12) ? undefined : "Số tháng gia hạn phải từ 1 đến 12.";
  const untilError = until ? undefined : "Hãy nhập ngày kết thúc gia hạn.";

  return (
    <Settings
      title="Thời gian gia hạn"
      valid={!monthsError && !untilError}
      save={() => put(`periods/${period.id}/extension`, { months, until })}
      done="Đã lưu thời gian gia hạn."
      onDone={onDone}
    >
      {(checked) => (
        <>
          <Field label="Số tháng gia hạn" error={checked ? monthsError : undefined}>
            <NumberInput value={months} onChange={setMonths} />
          </Field>
          <Field label="Ngày kết thúc gia hạn" error={checked ? untilError : undefined}>
            <DateTimeInput dateOnly value={until} onChange={setUntil} />
          </Field>
        </>
      )}
    </Settings>
  );
}

function EndedSettings({ period }: { period: Period }) {
  return (
    <>
      <Panel title="Thông số">
        <FactStrip
          items={[
            { label: "Nhắc trước hạn", value: period.remind_days && `${period.remind_days} ngày` },
            { label: "Dung lượng tệp", value: period.max_file_mb && `${period.max_file_mb} MB` },
          ]}
        />
      </Panel>
      <Panel title="Thời gian gia hạn">
        <FactStrip
          items={[
            { label: "Số tháng", value: period.extension_months },
            { label: "Ngày kết thúc", value: date(period.extension_until) },
          ]}
        />
      </Panel>
    </>
  );
}

interface DueProps {
  period: Period;
  deadline: Deadline;
  onClose: () => void;
  onDone: () => void;
}

function DueForm({ period, deadline, onClose, onDone }: DueProps) {
  const id = useId();
  const [due, setDue] = useState(deadline.due_at);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (!due) {
      return;
    }
    setSending(true);
    try {
      await put(`periods/${period.id}/deadlines/${deadline.id}`, { due_at: due });
      toast.ok("Đã lưu hạn nộp.");
      onDone();
      onClose();
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title={deadline.round ? `${deadline.name}, đợt báo cáo ${deadline.round}` : deadline.name}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" submit form={id} loading={sending}>
            Lưu hạn nộp
          </Button>
        </>
      }
    >
      <form id={id} noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
        {failure && <Strip tone="error">{failure}</Strip>}
        {endsPeriod(deadline) && <Strip tone="warn">Qua hạn này thì đợt khóa luận kết thúc.</Strip>}
        <Field label="Hạn nộp" hint="Hệ thống gửi email cho mọi SV của đợt." error={checked && !due ? "Hãy nhập hạn nộp." : undefined}>
          <DateTimeInput value={due} onChange={setDue} />
        </Field>
      </form>
    </Modal>
  );
}

export function PeriodDetail() {
  const { id } = useParams();
  const loaded = useLoad(() => readPeriod(Number(id)), [id]);
  const deadlines = useLoad(() => get<Deadline[]>(`periods/${id}/deadlines`), [id]);
  const students = useLoad(() => get<EnrolledStudent[]>(`periods/${id}/students`), [id]);
  const [tab, setTab] = useState<"deadlines" | "students">("deadlines");
  const [opened, setOpened] = useState<Deadline>();
  const period = loaded.data;
  const ended = Boolean(period?.ended_on);
  const error = loaded.error ?? deadlines.error ?? students.error;

  function reload() {
    loaded.reload();
    deadlines.reload();
    students.reload();
  }

  if (error) {
    return <PageState title="Đợt khóa luận" error={error} onRetry={reload} />;
  }
  return (
    <>
      <PageHead title={period ? `Đợt khóa luận ${period.year}` : "Đợt khóa luận"}>
        <Button to="/periods">Danh sách đợt</Button>
      </PageHead>
      {ended && (
        <div className="mb-5">
          <Strip>Đợt khóa luận đã kết thúc.</Strip>
        </div>
      )}
      <div className="mb-5 border-b border-line-soft">
        <Tabs
          label="Phần của đợt"
          items={[
            { value: "deadlines", label: "Hạn nộp và thông số" },
            { value: "students", label: "SV của đợt", count: students.data?.length },
          ]}
          value={tab}
          onChange={setTab}
        />
      </div>
      {period && tab === "students" && (
        <EnrolledStudents period={period} students={students.data} loading={students.loading} onDone={students.reload} />
      )}
      <div className={`grid items-start gap-5 lg:grid-cols-[2fr_1fr] ${tab === "deadlines" ? "" : "hidden"}`}>
        <Panel title="Hạn nộp" flush>
          <div className={ended ? "[&_tbody_tr:not(:last-child)]:pointer-events-none" : ""}>
            <Table
              columns={COLUMNS}
              rows={deadlines.data ?? []}
              loading={deadlines.loading}
              empty="Đợt này chưa có lần nộp nào"
              onOpen={(row) => (!ended || endsPeriod(row)) && setOpened(row)}
            />
          </div>
        </Panel>
        {period && (
          <div className="space-y-5">
            {ended ? (
              <EndedSettings period={period} />
            ) : (
              <>
                <Parameters period={period} onDone={loaded.reload} />
                <Extension period={period} onDone={loaded.reload} />
              </>
            )}
          </div>
        )}
      </div>
      {period && opened && <DueForm period={period} deadline={opened} onClose={() => setOpened(undefined)} onDone={reload} />}
    </>
  );
}
