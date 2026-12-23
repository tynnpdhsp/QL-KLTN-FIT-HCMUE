import { CalendarClock } from "lucide-react";
import { Link, useNavigate } from "react-router";
import { useMe } from "../app/session";
import { Bars } from "../components/Bars";
import { Button } from "../components/Button";
import { DeadlineList } from "../components/DeadlineList";
import { FactStrip } from "../components/FactStrip";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Stepper } from "../components/Stepper";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import type { WaitingForm } from "../model/form";
import type { Deadline, GuidedStudent, Home as HomeData, MyThesis, Task } from "../model/user";
import { get } from "../services/api";
import { date, dateTime, daysLeft } from "../utils/format";

const SHOWN = 5;

const FORMS: Column<WaitingForm>[] = [
  { title: "Mẫu", render: (row) => <Cell title={row.name} note={row.student} /> },
  { title: "Ngày gửi", align: "center", width: "22%", render: (row) => <span className="tabular-nums">{date(row.submitted_at)}</span> },
  { title: "Cấp đang chờ", align: "center", width: "30%", render: (row) => <StatusTag status={`Chờ ${row.level}`} /> },
];
const STUDENTS: Column<GuidedStudent>[] = [
  { title: "SV", render: (row) => <Cell title={row.name} note={row.topic} /> },
  { title: "Bước", align: "center", width: "22%", render: (row) => row.step },
  { title: "Trạng thái", align: "center", width: "24%", render: (row) => <StatusTag status={row.status} /> },
];

function comingDeadline({ deadlines, steps, task }: HomeData): Deadline | undefined {
  const open = deadlines.filter((item) => item.due_at && !item.locked);
  if (steps.length > 0) {
    return open.find((item) => item.due_at === task?.due_at);
  }
  return open.sort((a, b) => (a.due_at ?? "").localeCompare(b.due_at ?? ""))[0];
}

function StatCard({ card }: { card: HomeData["cards"][number] }) {
  const look = "group block rounded-panel bg-white px-4 py-4 shadow-panel sm:px-6";
  const content = (
    <>
      <span className={`block text-[15px] text-soft ${card.path ? "group-hover:text-primary group-hover:underline" : ""}`}>{card.label}</span>
      <span className="mt-1 block text-3xl font-semibold">{card.value}</span>
      <span className="mt-1 block text-[15px] text-soft">{card.note}</span>
    </>
  );
  return card.path ? (
    <Link to={card.path} className={look}>
      {content}
    </Link>
  ) : (
    <div className={look}>{content}</div>
  );
}

function TaskPanel({ task }: { task: Task }) {
  return (
    <Panel title="Bước hiện tại">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-4">
        <div className="min-w-0 flex-1 basis-72">
          <p className="text-xl font-semibold text-balance">{task.title}</p>
          <p className="mt-1.5 text-soft">{task.note}</p>
          {task.due_at && (
            <p className="mt-3 flex items-center gap-2 tabular-nums">
              <CalendarClock className="size-[18px] shrink-0 text-primary" />
              Hạn {dateTime(task.due_at)}, {daysLeft(task.due_at)}
            </p>
          )}
        </div>
        {task.path && (
          <Button kind={task.due_at ? "primary" : "default"} to={task.path}>
            {task.action}
          </Button>
        )}
      </div>
    </Panel>
  );
}

function ThesisPanel({ thesis }: { thesis: MyThesis }) {
  return (
    <Panel title="Khóa luận của bạn">
      <FactStrip
        items={[
          { label: "Tên đề tài", value: <span className="font-medium">{thesis.topic}</span>, wide: true },
          ...thesis.guides.map((guide) => ({ label: guide.role, value: guide.name })),
          { label: "Email GVHD", value: thesis.guides.map((guide) => guide.email).join(", ") },
          { label: "Bộ môn phụ trách", value: thesis.department },
        ]}
      />
    </Panel>
  );
}

function WaitingPanel() {
  const navigate = useNavigate();
  const forms = useLoad(() => get<WaitingForm[]>("forms/waiting"), []);
  const rows = forms.data ?? [];
  return (
    <Panel title="Mẫu chờ bạn xác nhận" extra={rows.length > SHOWN && <Button to="/approvals">Xem cả {rows.length} mẫu</Button>} flush>
      <Table
        columns={FORMS}
        rows={rows.slice(0, SHOWN)}
        loading={forms.loading}
        empty={forms.error ?? "Không có mẫu nào đang chờ bạn"}
        onOpen={(row) => void navigate(`/approvals/${row.id}`)}
      />
    </Panel>
  );
}

function Overview({ home }: { home: HomeData }) {
  const me = useMe();
  const approver = me.roles.some((role) => role === "GV" || role === "Bộ môn" || role === "BCN Khoa");
  return (
    <>
      {home.task && <TaskPanel task={home.task} />}
      {home.thesis && <ThesisPanel thesis={home.thesis} />}
      {approver && <WaitingPanel />}
      {home.students && home.students.length > 0 && (
        <Panel title="SV bạn đang hướng dẫn" flush>
          <Table columns={STUDENTS} rows={home.students} empty="" />
        </Panel>
      )}
      {home.charts.map((chart) => (
        <Panel key={chart.title} title={chart.title}>
          <Bars bars={chart.bars} unit={chart.unit} />
        </Panel>
      ))}
    </>
  );
}

export function Home() {
  const me = useMe();
  const { data: home, error, reload } = useLoad(() => get<HomeData>("home"), []);

  return (
    <>
      <PageHead title="Trang chủ" note={me.period ? `Đợt khóa luận năm học ${me.period.year}` : "Chưa có đợt khóa luận đang mở"} />
      {error && <LoadError message={error} onRetry={reload} />}
      {home && (
        <div className="space-y-5">
          {home.cards.length > 0 && (
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-[repeat(auto-fit,minmax(210px,1fr))] sm:gap-5">
              {home.cards.map((card) => (
                <StatCard key={card.label} card={card} />
              ))}
            </div>
          )}
          {home.steps.length > 0 && (
            <Panel title="Tiến trình khóa luận" flush>
              <Stepper steps={home.steps} />
            </Panel>
          )}
          <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
            <div className="space-y-5 empty:hidden">
              <Overview home={home} />
            </div>
            {home.deadlines.length > 0 && (
              <Panel title="Hạn nộp" flush>
                <DeadlineList deadlines={home.deadlines} coming={comingDeadline(home)} />
              </Panel>
            )}
          </div>
        </div>
      )}
    </>
  );
}
