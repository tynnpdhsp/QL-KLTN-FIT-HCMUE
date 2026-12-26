import type { ReactNode } from "react";
import { Link, useNavigate } from "react-router";
import { useMe } from "../app/session";
import { Bars } from "../components/Bars";
import { Button } from "../components/Button";
import { DeadlineList } from "../components/DeadlineList";
import { FactRows } from "../components/FactRows";
import { Figures } from "../components/Figures";
import { Hero } from "../components/Hero";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { ProgressMap } from "../components/ProgressMap";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import type { WaitingForm } from "../model/form";
import { comingDeadline, ownDeadlines, WORKS } from "../model/home";
import type { GuidedStudent, Home as HomeData, Me, MyThesis, RoleName, Task } from "../model/user";
import { get } from "../services/api";
import { date, dateTime, daysLeft } from "../utils/format";

const SHOWN = 5;
const STAFF: RoleName[] = ["Quản trị", "BCN Khoa", "Thư ký khoa"];

const FORMS: Column<WaitingForm>[] = [
  { title: "Biểu mẫu", render: (row) => <Cell title={row.name} note={row.student} /> },
  { title: "Ngày gửi", align: "center", width: "22%", render: (row) => <span className="tabular-nums">{date(row.submitted_at)}</span> },
  { title: "Cấp đang chờ", align: "center", width: "30%", render: (row) => <StatusTag status={`Chờ ${row.level}`} /> },
];
const STUDENTS: Column<GuidedStudent>[] = [
  { title: "SV", render: (row) => <Cell title={row.name} note={row.topic} /> },
  { title: "Bước", align: "center", width: "22%", render: (row) => row.step },
  { title: "Trạng thái", align: "center", width: "28%", render: (row) => <StatusTag status={row.status} /> },
];

function TaskHero({ task }: { task: Task }) {
  const note = (
    <>
      {task.due_at && <span className="block">{`Hạn ${dateTime(task.due_at)}, ${daysLeft(task.due_at)}.`}</span>}
      {task.note}
    </>
  );
  return (
    <Hero title={task.title} note={note}>
      {task.path && (
        <Button kind={task.due_at ? "primary" : "default"} to={task.path}>
          {task.action}
        </Button>
      )}
    </Hero>
  );
}

function WorkHero({ waiting }: { waiting: Me["waiting"] }) {
  const works = WORKS.filter((work) => waiting[work.path]);
  const names = works.map((work) => `${waiting[work.path]} ${work.what}`);
  const total = works.reduce((sum, work) => sum + (waiting[work.path] ?? 0), 0);
  if (works.length === 0) {
    return <Hero title="Không có việc nào đang chờ bạn" />;
  }
  return (
    <Hero
      title={works.length === 1 ? names[0] : `${total} việc đang chờ bạn`}
      note={works.length === 1 ? works[0]?.note : `Gồm ${names.join(", ")}.`}
    >
      {works.map((work, index) => (
        <Button key={work.path} kind={index === 0 ? "primary" : "default"} to={work.path}>
          {work.action}
        </Button>
      ))}
    </Hero>
  );
}

function Welcome({ task }: { task: Task | null }) {
  const me = useMe();
  if (!me.period) {
    return (
      <Hero title="Chưa có đợt khóa luận đang mở">
        {me.roles.includes("Quản trị") && (
          <Button kind="primary" to="/periods">
            Xem các đợt khóa luận
          </Button>
        )}
      </Hero>
    );
  }
  if (task) {
    return <TaskHero task={task} />;
  }
  if (me.roles.includes("SV")) {
    return <Hero title="Bạn chưa có trong đợt khóa luận này" note={`Đợt đang mở là năm học ${me.period.year}.`} />;
  }
  return <WorkHero waiting={me.waiting} />;
}

function Lifted({ children }: { children: ReactNode }) {
  return <section className="relative -mt-11.5 rounded-panel bg-white shadow-float">{children}</section>;
}

function ThesisPanel({ thesis }: { thesis: MyThesis }) {
  return (
    <Panel title="Khóa luận của bạn" flush>
      <FactRows
        items={[
          { label: "Tên đề tài", value: <span className="font-semibold">{thesis.topic}</span> },
          ...thesis.guides.map((guide) => ({
            label: guide.role,
            value: (
              <>
                {guide.name},{" "}
                <a href={`mailto:${guide.email}`} className="text-link hover:underline">
                  {guide.email}
                </a>
              </>
            ),
          })),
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
    <Panel title="Biểu mẫu chờ bạn xác nhận" extra={rows.length > SHOWN && <Button to="/approvals">Xem cả {rows.length} biểu mẫu</Button>} flush>
      <Table
        columns={FORMS}
        rows={rows.slice(0, SHOWN)}
        loading={forms.loading}
        empty={forms.error ?? "Không có biểu mẫu nào đang chờ bạn"}
        onOpen={(row) => void navigate(`/approvals/${row.id}`)}
      />
    </Panel>
  );
}

function CardsPanel({ cards }: { cards: HomeData["cards"] }) {
  return (
    <Panel title="Số liệu của đợt" flush>
      <FactRows
        items={cards.map((card) => ({
          label: card.label,
          value: (
            <>
              <span className="inline-block w-12 font-semibold tabular-nums">{card.value}</span>
              {card.path ? (
                <Link to={card.path} className="text-link hover:underline">
                  {card.note}
                </Link>
              ) : (
                <span className="text-soft">{card.note}</span>
              )}
            </>
          ),
        }))}
      />
    </Panel>
  );
}

export function Home() {
  const me = useMe();
  const navigate = useNavigate();
  const { data: home, error, reload } = useLoad(() => get<HomeData>("home"), []);
  if (error) {
    return <PageState title="Trang chủ" error={error} onRetry={reload} />;
  }
  if (!home) {
    return <Hero />;
  }

  const staff = me.roles.some((role) => STAFF.includes(role));
  const [overview, ...charts] = staff ? home.charts : [undefined, ...home.charts];
  const deadlines = home.steps.length > 0 ? ownDeadlines(home) : home.deadlines;
  return (
    <>
      <Welcome task={home.task} />
      {home.steps.length > 0 && (
        <Lifted>
          <ProgressMap steps={home.steps} round={home.round} />
        </Lifted>
      )}
      {overview && (
        <Lifted>
          <Figures titled label={overview.title} items={overview.bars.map((bar) => ({ label: bar.label, value: `${bar.value} ${overview.unit}` }))} />
        </Lifted>
      )}
      {!staff && home.cards.length > 0 && (
        <Lifted>
          <Figures label="Số liệu của bạn" items={home.cards.map((card) => ({ ...card, value: String(card.value) }))} />
        </Lifted>
      )}
      <div className="mt-9 grid items-start gap-x-14 gap-y-9 lg:grid-cols-[3fr_2fr]">
        <div className="space-y-9 empty:hidden">
          {home.thesis && <ThesisPanel thesis={home.thesis} />}
          {me.waiting["/approvals"] && <WaitingPanel />}
          {home.students && home.students.length > 0 && (
            <Panel title="SV bạn đang hướng dẫn" flush>
              <Table
                columns={STUDENTS}
                rows={home.students}
                empty=""
                canOpen={(row) => row.outline_id !== null}
                onOpen={(row) => void navigate(`/approvals/${row.outline_id}`)}
              />
            </Panel>
          )}
          {charts.map(
            (chart) =>
              chart && (
                <Panel key={chart.title} title={chart.title} flush>
                  <div className="pt-3">
                    <Bars bars={chart.bars} unit={chart.unit} />
                  </div>
                </Panel>
              ),
          )}
          {staff && home.cards.length > 0 && <CardsPanel cards={home.cards} />}
        </div>
        {deadlines.length > 0 && (
          <Panel title={`Hạn nộp năm học ${me.period?.year}`} flush>
            <DeadlineList deadlines={deadlines} coming={comingDeadline(deadlines, home)} />
          </Panel>
        )}
      </div>
    </>
  );
}
