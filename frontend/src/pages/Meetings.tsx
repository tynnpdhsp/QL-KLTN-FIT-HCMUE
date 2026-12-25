import { useMe } from "../app/session";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { Cell, type Column, Table } from "../components/Table";
import { useLoad } from "../hooks/useLoad";
import type { Meeting } from "../model/council";
import { get } from "../services/api";
import { dateTime } from "../utils/format";

const WHEN: Column<Meeting> = {
  title: "Thời gian, địa điểm",
  width: "24%",
  render: (row) => <Cell title={<span className="tabular-nums">{dateTime(row.at)}</span>} note={row.place} />,
};

const COUNCIL: Column<Meeting> = {
  title: "Hội đồng",
  render: (row) => (
    <div className="text-right sm:text-left">
      <Cell title={row.council} note={row.duty && `Bạn là ${row.duty}`} />
    </div>
  ),
};

const CASES: Column<Meeting> = {
  title: "SV",
  width: "46%",
  render: (row) => (
    <ul className="space-y-2 text-right sm:text-left">
      {row.cases.length === 0 && <li className="text-soft">Chưa có SV</li>}
      {row.cases.map((item) => (
        <li key={item.id}>
          {item.student}
          {item.guided && <span className="text-soft">, bạn hướng dẫn</span>}
          <span className="block text-[15px] text-soft">{item.topic}</span>
        </li>
      ))}
    </ul>
  ),
};

export function Meetings() {
  const me = useMe();
  const meetings = useLoad(() => get<Meeting[]>("meetings"), []);
  const note = me.period ? `Năm học ${me.period.year}` : undefined;
  if (meetings.error || !meetings.data) {
    return <PageState title="Lịch họp hội đồng" note={note} error={meetings.error} onRetry={meetings.reload} />;
  }
  const columns = me.roles.includes("SV") ? [WHEN, COUNCIL] : [WHEN, COUNCIL, CASES];
  const coming = meetings.data.filter((item) => !item.over);
  const past = meetings.data.filter((item) => item.over);
  const key = (row: Meeting) => `${row.council} ${row.at} ${row.place}`;
  return (
    <>
      <PageHead title="Lịch họp hội đồng" note={note} />
      <div className="space-y-10">
        <Panel title="Sắp họp" flush>
          <Table columns={columns} rows={coming} rowKey={key} empty="Không có buổi họp nào sắp tới liên quan tới bạn" />
        </Panel>
        {past.length > 0 && (
          <Panel title="Đã họp" flush>
            <Table columns={columns} rows={past} rowKey={key} empty="" />
          </Panel>
        )}
      </div>
    </>
  );
}
