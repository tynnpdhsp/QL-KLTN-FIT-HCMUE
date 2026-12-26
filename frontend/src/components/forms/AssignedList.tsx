import { useMe } from "../../app/session";
import { useListView } from "../../hooks/useListView";
import { useLoad } from "../../hooks/useLoad";
import type { AssignedForm } from "../../model/form";
import { get } from "../../services/api";
import { dateTime } from "../../utils/format";
import { LoadError } from "../LoadError";
import { PageHead } from "../PageHead";
import { Panel } from "../Panel";
import { Cell, type Column, Table } from "../Table";
import { StatusTag } from "../Tag";

function columns(time: string): Column<AssignedForm>[] {
  return [
    { title: "SV", render: (row) => <Cell title={row.student} note={row.topic} /> },
    {
      title: time,
      align: "center",
      width: "22%",
      render: (row) => (
        <div className="text-right tabular-nums sm:text-center">
          {dateTime(row.meets_at) || "–"}
          {row.place && <div className="text-[15px] text-soft">{row.place}</div>}
        </div>
      ),
    },
    { title: "Biên bản", align: "center", width: "27%", render: (row) => <StatusTag status={row.minutes ?? "Chưa lập"} /> },
  ];
}

interface Props {
  title: string;
  time: string;
  source: string;
  page: string;
  empty: string;
}

export function AssignedList({ title, time, source, page, empty }: Props) {
  const me = useMe();
  const { view, show, open } = useListView(page, { page: 1 });
  const rows = useLoad(() => get<AssignedForm[]>(source), [source]);

  return (
    <>
      <PageHead title={title} note={me.period ? `Năm học ${me.period.year}` : undefined} />
      <Panel flush>
        {rows.error ? (
          <LoadError message={rows.error} onRetry={rows.reload} />
        ) : (
          <Table
            columns={columns(time)}
            rows={rows.data ?? []}
            loading={rows.loading}
            empty={empty}
            page={view.page}
            onPage={(next) => show({ page: next })}
            onOpen={(row) => open(row.id)}
          />
        )}
      </Panel>
    </>
  );
}
