import { useMe } from "../app/session";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { SearchBox } from "../components/SearchBox";
import { Cell, type Column, Table } from "../components/Table";
import { Tabs } from "../components/Tabs";
import { StatusTag } from "../components/Tag";
import { useListView } from "../hooks/useListView";
import { useLoad } from "../hooks/useLoad";
import type { AnsweredForm, WaitingForm } from "../model/form";
import { get } from "../services/api";
import { dateTime } from "../utils/format";
import { matches } from "../utils/search";

type Tab = "waiting" | "answered";
type Row = WaitingForm | AnsweredForm;

const FORM: Column<Row> = { title: "Biểu mẫu", width: "25%", render: (row) => <Cell title={row.name} note={row.student} /> };
const TOPIC: Column<Row> = { title: "Đề tài", render: (row) => <span className="text-right sm:text-left">{row.topic}</span> };

const WAITING: Column<WaitingForm>[] = [
  FORM,
  TOPIC,
  { title: "Ngày gửi", align: "center", width: "18%", render: (row) => <span className="tabular-nums">{dateTime(row.submitted_at)}</span> },
  { title: "Cấp đang chờ", align: "center", width: "21%", render: (row) => <StatusTag status={`Chờ ${row.level}`} /> },
];

function answeredColumns(me: number): Column<AnsweredForm>[] {
  return [
    FORM,
    TOPIC,
    {
      title: "Kết quả",
      align: "center",
      width: "20%",
      render: (row) => (
        <div className="text-right sm:text-center">
          <StatusTag status={row.result} />
          <div className="mt-1 text-[15px] text-soft">
            {row.person_id === me ? "Bạn" : row.person}, <span className="whitespace-nowrap tabular-nums">{dateTime(row.answered_at)}</span>
          </div>
        </div>
      ),
    },
    { title: "Trạng thái biểu mẫu", align: "center", width: "19%", render: (row) => <StatusTag status={row.status} /> },
  ];
}

export function Approvals() {
  const me = useMe();
  const waiting = useLoad(() => get<WaitingForm[]>("forms/waiting"), []);
  const answered = useLoad(() => get<AnsweredForm[]>("forms/answered"), []);
  const { view, show, open } = useListView("/approvals", { tab: "waiting" as Tab, query: "", page: 1 });
  const error = waiting.error ?? answered.error;
  const pick = <T extends Row>(rows: T[] | undefined) => rows?.filter((row) => matches(`${row.name} ${row.student} ${row.code} ${row.topic}`, view.query));
  const waits = pick(waiting.data);
  const given = pick(answered.data);
  const paging = { page: view.page, onPage: (page: number) => show({ page }), onOpen: (row: Row) => open(row.id) };

  function reload() {
    waiting.reload();
    answered.reload();
  }

  return (
    <>
      <PageHead title="Xác nhận biểu mẫu" note={me.period ? `Năm học ${me.period.year}` : undefined} />
      <Panel
        extra={
          <div className="flex w-full flex-wrap items-center gap-x-5 gap-y-3 max-sm:pb-3">
            <div className="mr-auto">
              <Tabs
                label="Tình trạng"
                items={[
                  { value: "waiting", label: "Chờ xác nhận", count: waits?.length },
                  { value: "answered", label: "Đã xác nhận", count: given?.length },
                ]}
                value={view.tab}
                onChange={(tab) => show({ tab })}
              />
            </div>
            <div className="w-full sm:w-88 sm:pb-2">
              <SearchBox label="Tìm SV, đề tài hoặc tên biểu mẫu" value={view.query} onChange={(query) => show({ query })} />
            </div>
          </div>
        }
        flush
      >
        {error ? (
          <LoadError message={error} onRetry={reload} />
        ) : view.tab === "waiting" ? (
          <Table
            {...paging}
            columns={WAITING}
            rows={waits ?? []}
            loading={waiting.loading}
            empty={view.query ? "Không tìm thấy biểu mẫu phù hợp" : "Không có biểu mẫu nào đang chờ bạn xác nhận"}
          />
        ) : (
          <Table
            {...paging}
            columns={answeredColumns(me.id)}
            rows={given ?? []}
            loading={answered.loading}
            empty={view.query ? "Không tìm thấy biểu mẫu phù hợp" : "Bạn chưa xác nhận biểu mẫu nào trong đợt này"}
          />
        )}
      </Panel>
    </>
  );
}
