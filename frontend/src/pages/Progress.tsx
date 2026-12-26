import { useMe } from "../app/session";
import { LoadError } from "../components/LoadError";
import { Select } from "../components/inputs";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { PercentBar } from "../components/reports/PercentBar";
import { SearchBox } from "../components/SearchBox";
import { Cell, type Column, Table } from "../components/Table";
import { Tabs } from "../components/Tabs";
import { StatusTag } from "../components/Tag";
import { useListView } from "../hooks/useListView";
import { useLoad } from "../hooks/useLoad";
import { arrange, doneText, type FollowedStudent, type Order, ORDERS, type Scope, SCOPES } from "../model/progress";
import { get } from "../services/api";
import { date, daysAgo } from "../utils/format";
import { matches } from "../utils/search";

const EMPTY: Record<Scope, string> = {
  guided: "Bạn chưa hướng dẫn SV nào trong đợt này",
  department: "Chưa có SV nào làm đề tài của bộ môn",
  faculty: "Chưa có SV nào được BCN Khoa đồng ý đề tài",
};

function Percent({ row }: { row: FollowedStudent }) {
  if (row.percent === null) {
    return <span className="text-soft">{row.total === 0 ? "Chưa có kế hoạch" : "–"}</span>;
  }
  return (
    <div className="w-48 max-w-full">
      <p className="mb-1.5 flex items-baseline justify-between gap-2">
        <span className="font-medium tabular-nums">{row.percent}%</span>
        <span className="text-[15px] whitespace-nowrap text-soft">{doneText(row.done, row.total)}</span>
      </p>
      <PercentBar percent={row.percent} />
    </div>
  );
}

const COLUMNS: Column<FollowedStudent>[] = [
  { title: "SV", render: (row) => <Cell title={row.name} note={row.topic} /> },
  { title: "Bước", align: "center", width: "16%", render: (row) => <span className="text-right sm:text-center">{row.step}</span> },
  { title: "Tiến độ", width: "18%", render: (row) => <Percent row={row} /> },
  {
    title: "Báo cáo mới nhất",
    align: "center",
    width: "15%",
    render: (row) =>
      row.sent_on ? (
        <div className="text-right tabular-nums sm:text-center">
          {date(row.sent_on)}
          <div className="text-[15px] text-soft">{daysAgo(row.sent_on)}</div>
        </div>
      ) : (
        <span className="text-soft">Chưa có báo cáo</span>
      ),
  },
  {
    title: "Góp ý của GVHD",
    align: "center",
    width: "14%",
    render: (row) => (row.sent_on ? <StatusTag status={row.commented ? "Đã góp ý" : "Chưa góp ý"} /> : "–"),
  },
];

export function Progress() {
  const me = useMe();
  const scopes = SCOPES.filter((item) => me.roles.includes(item.role));
  const students = useLoad(() => get<FollowedStudent[]>("progress"), []);
  const { view, show, open } = useListView("/progress", { scope: null as Scope | null, query: "", order: "stale" as Order, page: 1 });
  const found = (students.data ?? []).filter((row) => matches(`${row.name} ${row.code} ${row.topic}`, view.query));
  const within = (scope: Scope) => found.filter((row) => row.scopes.includes(scope));
  const filled = scopes.find((item) => students.data?.some((row) => row.scopes.includes(item.value))) ?? scopes[0];
  const scope = view.scope ?? filled?.value ?? "guided";
  const rows = arrange(within(scope), view.order);
  return (
    <>
      <PageHead title="Tiến độ của SV" note={me.period ? `Năm học ${me.period.year}` : undefined} />
      <Panel
        extra={
          <div className="flex w-full flex-wrap items-center gap-x-4 gap-y-3 max-sm:pb-3">
            <div className="mr-auto">
              {scopes.length > 1 ? (
                <Tabs
                  label="Phạm vi"
                  items={scopes.map(({ value, label }) => ({ value, label, count: students.data && within(value).length }))}
                  value={scope}
                  onChange={(next) => show({ scope: next })}
                />
              ) : (
                <h2 className="text-lg font-semibold">{students.data ? `${rows.length} SV đã có đề tài` : "SV đã có đề tài"}</h2>
              )}
            </div>
            <div className="w-full sm:w-72 sm:pb-2">
              <SearchBox label="Tìm SV hoặc đề tài" value={view.query} onChange={(query) => show({ query })} />
            </div>
            <div className="w-full sm:w-62 sm:pb-2">
              <Select label="Xếp theo" options={[...ORDERS]} value={view.order} onChange={(order) => show({ order: order ?? "stale" })} />
            </div>
          </div>
        }
        flush
      >
        {students.error ? (
          <LoadError message={students.error} onRetry={students.reload} />
        ) : (
          <Table
            columns={COLUMNS}
            rows={rows}
            loading={students.loading}
            empty={view.query ? "Không tìm thấy SV phù hợp" : EMPTY[scope]}
            page={view.page}
            onPage={(page) => show({ page })}
            onOpen={(row) => open(row.id)}
          />
        )}
      </Panel>
    </>
  );
}
