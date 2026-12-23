import { useNavigate } from "react-router";
import { useMe } from "../app/session";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import type { AssignedOutline } from "../model/outline";
import { get } from "../services/api";
import { dateTime } from "../utils/format";

const COLUMNS: Column<AssignedOutline>[] = [
  { title: "SV", render: (row) => <Cell title={row.student} note={row.topic} /> },
  {
    title: "Thời gian họp",
    align: "center",
    width: "22%",
    render: (row) => (
      <div className="text-right tabular-nums sm:text-center">
        {dateTime(row.meets_at) || "–"}
        {row.place && <div className="text-[15px] text-soft">{row.place}</div>}
      </div>
    ),
  },
  { title: "Biên bản", align: "center", width: "26%", render: (row) => <StatusTag status={row.minutes ?? "Chưa lập"} /> },
];

export function OutlineMinutes() {
  const me = useMe();
  const navigate = useNavigate();
  const outlines = useLoad(() => get<AssignedOutline[]>("outlines/assigned"), []);

  return (
    <>
      <PageHead title="Biên bản thông qua đề cương" />
      <Panel title={me.period && `Năm học ${me.period.year}`} flush>
        {outlines.error ? (
          <LoadError message={outlines.error} onRetry={outlines.reload} />
        ) : (
          <Table
            columns={COLUMNS}
            rows={outlines.data ?? []}
            loading={outlines.loading}
            empty="Chưa có đề cương nào được gán cho hội đồng của bạn"
            onOpen={(row) => void navigate(`/outline-minutes/${row.id}`)}
          />
        )}
      </Panel>
    </>
  );
}
