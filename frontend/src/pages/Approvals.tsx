import { useNavigate } from "react-router";
import { useMe } from "../app/session";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import type { WaitingForm } from "../model/form";
import { get } from "../services/api";
import { dateTime } from "../utils/format";

const COLUMNS: Column<WaitingForm>[] = [
  { title: "Mẫu", width: "25%", render: (row) => <Cell title={row.name} note={row.student} /> },
  { title: "Đề tài", render: (row) => <span className="text-right sm:text-left">{row.topic}</span> },
  { title: "Ngày gửi", align: "center", width: "18%", render: (row) => <span className="tabular-nums">{dateTime(row.submitted_at)}</span> },
  { title: "Cấp đang chờ", align: "center", width: "21%", render: (row) => <StatusTag status={`Chờ ${row.level}`} /> },
];

export function Approvals() {
  const me = useMe();
  const navigate = useNavigate();
  const forms = useLoad(() => get<WaitingForm[]>("forms/waiting"), []);

  return (
    <>
      <PageHead title="Mẫu chờ xác nhận" note={me.period ? `Năm học ${me.period.year}` : undefined} />
      <Panel flush>
        {forms.error ? (
          <LoadError message={forms.error} onRetry={forms.reload} />
        ) : (
          <Table
            columns={COLUMNS}
            rows={forms.data ?? []}
            loading={forms.loading}
            empty="Không có mẫu nào đang chờ bạn xác nhận"
            onOpen={(row) => void navigate(`/approvals/${row.id}`)}
          />
        )}
      </Panel>
    </>
  );
}
