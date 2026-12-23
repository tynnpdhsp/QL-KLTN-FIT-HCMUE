import { Plus } from "lucide-react";
import { type FormEvent, useId, useState } from "react";
import { useNavigate } from "react-router";
import { Button } from "../components/Button";
import { toast } from "../components/feedback";
import { Field } from "../components/Field";
import { NumberInput } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { isWithin, type Period, periodStatus, schoolYear } from "../model/period";
import { get, post } from "../services/api";
import { date } from "../utils/format";

const COLUMNS: Column<Period>[] = [
  { title: "Năm học", render: (row) => <Cell title={row.year} note={row.current && "Đợt đang diễn ra"} /> },
  { title: "Trạng thái", align: "center", width: "18%", render: (row) => <StatusTag status={periodStatus(row)} /> },
  { title: "Nhắc trước hạn", align: "center", width: "17%", render: (row) => (row.remind_days ? `${row.remind_days} ngày` : "–") },
  { title: "Dung lượng tệp", align: "center", width: "17%", render: (row) => (row.max_file_mb ? `${row.max_file_mb} MB` : "–") },
  {
    title: "Gia hạn",
    align: "center",
    width: "24%",
    render: (row) => (row.extension_months ? `${row.extension_months} tháng, đến ${date(row.extension_until)}` : "–"),
  },
];

function NewPeriod({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const id = useId();
  const [year, setYear] = useState<number | null>(null);
  const [error, setError] = useState<string>();
  const [sending, setSending] = useState(false);
  const valid = isWithin(year, 2000, 2100);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!valid) {
      setError("Năm bắt đầu không hợp lệ.");
      return;
    }
    setSending(true);
    try {
      await post("periods", { start_year: year });
      toast.ok(`Đã tạo đợt khóa luận năm học ${schoolYear(year)}.`);
      onDone();
      onClose();
    } catch (reason) {
      setError((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title="Tạo đợt khóa luận"
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" submit form={id} loading={sending}>
            Tạo đợt
          </Button>
        </>
      }
    >
      <form id={id} noValidate onSubmit={(event) => void submit(event)}>
        <Field label="Năm bắt đầu" hint={valid ? `Năm học ${schoolYear(year)}` : undefined} error={error}>
          <NumberInput
            value={year}
            onChange={(value) => {
              setYear(value);
              setError(undefined);
            }}
          />
        </Field>
      </form>
    </Modal>
  );
}

export function Periods() {
  const navigate = useNavigate();
  const periods = useLoad(() => get<Period[]>("periods"), []);
  const [adding, setAdding] = useState(false);

  return (
    <>
      <PageHead title="Đợt khóa luận">
        <Button kind="primary" icon={<Plus />} onClick={() => setAdding(true)}>
          Tạo đợt
        </Button>
      </PageHead>
      <Panel flush>
        {periods.error ? (
          <LoadError message={periods.error} onRetry={periods.reload} />
        ) : (
          <Table
            columns={COLUMNS}
            rows={periods.data ?? []}
            loading={periods.loading}
            empty="Chưa có đợt khóa luận nào"
            onOpen={(row) => void navigate(`/periods/${row.id}`)}
          />
        )}
      </Panel>
      {adding && <NewPeriod onClose={() => setAdding(false)} onDone={periods.reload} />}
    </>
  );
}
