import { ChevronRight } from "lucide-react";
import { Link } from "react-router";
import { useMe } from "../app/session";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { deadlineStatus } from "../model/status";
import type { Home as HomeData } from "../model/user";
import { get } from "../services/api";
import { dateTime, daysLeft } from "../utils/format";

type Deadline = HomeData["deadlines"][number];

const COLUMNS: Column<Deadline>[] = [
  { title: "Lần nộp", render: (row) => <Cell title={row.name} note={row.round && `Đợt báo cáo ${row.round}`} /> },
  {
    title: "Hạn nộp",
    align: "center",
    width: "30%",
    render: (row) =>
      row.due_at ? (
        <div className="text-right tabular-nums sm:text-center">
          {dateTime(row.due_at)}
          <div className="text-[15px] text-soft">{daysLeft(row.due_at)}</div>
        </div>
      ) : (
        "–"
      ),
  },
  { title: "Trạng thái", align: "center", width: "20%", render: (row) => <StatusTag status={deadlineStatus(row)} /> },
];

function StatCard({ card }: { card: HomeData["cards"][number] }) {
  const content = (
    <>
      <span className="block text-[15px] text-soft group-hover:text-primary group-hover:underline">{card.label}</span>
      <span className="mt-1.5 block text-3xl font-semibold tabular-nums">{card.value}</span>
    </>
  );
  const look = "group block rounded-panel bg-white px-5 py-4 shadow-panel sm:px-6 sm:py-5";
  return card.path ? (
    <Link to={card.path} className={look}>
      {content}
    </Link>
  ) : (
    <div className={look}>{content}</div>
  );
}

export function Home() {
  const me = useMe();
  const home = useLoad(() => get<HomeData>("home"), []);
  const { cards = [], deadlines = [], steps = [] } = home.data ?? {};

  return (
    <>
      <PageHead title="Trang chủ" note={me.period ? `Đợt khóa luận năm học ${me.period.year}` : "Chưa có đợt khóa luận đang mở"} />
      {home.error ? (
        <LoadError message={home.error} onRetry={home.reload} />
      ) : (
        <div className="space-y-5">
          {cards.length > 0 && (
            <div className="grid grid-cols-[repeat(auto-fit,minmax(150px,1fr))] gap-3 sm:gap-5">
              {cards.map((card) => (
                <StatCard key={card.label} card={card} />
              ))}
            </div>
          )}
          {steps.length > 0 && (
            <Panel title="Tiến trình khóa luận" flush>
              <ol className="grid divide-line-soft max-md:divide-y md:grid-cols-4 md:divide-x">
                {steps.map((step, index) => (
                  <li key={step.name}>
                    <Link to={step.path} className="flex h-full items-center gap-3 px-4 py-4 hover:bg-head sm:px-6">
                      <span className="min-w-0 flex-1">
                        <span className="block font-medium">
                          {index + 1}. {step.name}
                        </span>
                        <span className="mt-1.5 block">
                          <StatusTag status={step.status} />
                        </span>
                      </span>
                      <ChevronRight className="size-5 shrink-0 text-hint" />
                    </Link>
                  </li>
                ))}
              </ol>
            </Panel>
          )}
          <Panel title="Hạn nộp" flush>
            <Table
              columns={COLUMNS}
              rows={deadlines}
              rowKey={(row) => `${row.name} ${row.round}`}
              loading={home.loading}
              empty="Chưa có hạn nộp nào"
            />
          </Panel>
        </div>
      )}
    </>
  );
}
