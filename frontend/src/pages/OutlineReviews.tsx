import { useMe } from "../app/session";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";
import { useListView } from "../hooks/useListView";
import { useLoad } from "../hooks/useLoad";
import type { ReviewRow } from "../model/outline";
import { get } from "../services/api";
import { dateTime } from "../utils/format";

const REVIEWS: Record<string, string> = { "Hoàn thành": "Đã ký" };

const COLUMNS: Column<ReviewRow>[] = [
  { title: "SV", render: (row) => <Cell title={row.student} note={row.topic} /> },
  {
    title: "Lịch họp",
    align: "center",
    width: "19%",
    render: (row) => (
      <div className="text-right tabular-nums sm:text-center">
        {dateTime(row.meets_at) || "–"}
        {row.place && <div className="text-[15px] text-soft">{row.place}</div>}
      </div>
    ),
  },
  { title: "Hội đồng kết luận", align: "center", width: "19%", render: (row) => <StatusTag status={row.stage} /> },
  { title: "Phiếu của bạn", align: "center", width: "16%", render: (row) => <StatusTag status={REVIEWS[row.review ?? ""] ?? row.review ?? "Chưa lập"} /> },
];

export function OutlineReviews() {
  const me = useMe();
  const { view, show, open } = useListView("/outline-reviews", { page: 1 });
  const rows = useLoad(() => get<ReviewRow[]>("outlines/reviews"), []);
  return (
    <>
      <PageHead title="Nhận xét đề cương" note={me.period ? `Năm học ${me.period.year}` : undefined} />
      <Panel flush>
        {rows.error ? (
          <LoadError message={rows.error} onRetry={rows.reload} />
        ) : (
          <Table
            columns={COLUMNS}
            rows={rows.data ?? []}
            loading={rows.loading}
            empty="Chưa có đề cương nào được gán cho hội đồng của bạn"
            page={view.page}
            onPage={(page) => show({ page })}
            onOpen={(row) => open(row.id)}
          />
        )}
      </Panel>
    </>
  );
}
