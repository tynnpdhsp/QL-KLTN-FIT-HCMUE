import { useState } from "react";
import { Select } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Strip } from "../components/Strip";
import { Cell, type Column, Table } from "../components/Table";
import { Tag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { type Round, roundName } from "../model/period";
import type { RemunerationNumbers, RemunerationRow, RemunerationTable } from "../model/remuneration";
import { get } from "../services/api";

const NUMBERS: { key: keyof RemunerationNumbers; title: string }[] = [
  { key: "supervised", title: "Đề tài hướng\u00a0dẫn" },
  { key: "paid", title: "Được thanh\u00a0toán" },
  { key: "chair", title: "Chủ tịch" },
  { key: "secretary", title: "Thư ký" },
  { key: "reviewer", title: "Ủy viên phản\u00a0biện" },
];

function digits(value: number) {
  return <span className="tabular-nums">{value}</span>;
}

const COLUMNS: Column<RemunerationRow>[] = [
  { title: "GV", render: (row) => <Cell title={row.lecturer.name} note={row.lecturer.degree} /> },
  ...NUMBERS.map(
    ({ key, title }): Column<RemunerationRow> => ({ title, align: "center", width: "13%", render: (row) => digits(row[key]) }),
  ),
];
const NOTE: Column<RemunerationRow> = {
  title: "Ghi chú",
  align: "center",
  width: "15%",
  render: (row) => (row.adjusted ? <Tag>Đã điều chỉnh</Tag> : "–"),
};

export function Remuneration() {
  const rounds = useLoad(() => get<Round[]>("periods/rounds"), []);
  const [chosen, setChosen] = useState<number | null>(null);
  const round = rounds.data?.find((item) => item.id === chosen) ?? rounds.data?.[0];
  const table = useLoad(async () => (round ? get<RemunerationTable>(`remuneration?round_id=${round.id}`) : undefined), [round?.id]);
  const { rows = [], total, limit } = table.data ?? {};
  const adjusted = rows.some((row) => row.adjusted);
  const error = rounds.error ?? table.error;

  function reload() {
    rounds.reload();
    table.reload();
  }

  return (
    <>
      <PageHead title="Thống kê thù lao">
        {round && (
          <div className="w-72">
            <Select
              label="Đợt báo cáo"
              options={(rounds.data ?? []).map((item) => ({ value: item.id, label: roundName(item) }))}
              value={round.id}
              onChange={setChosen}
            />
          </div>
        )}
      </PageHead>
      {limit !== undefined && (
        <div className="mb-5">
          <Strip>Mỗi GV được thanh toán tối đa {limit} đề tài trong một năm học.</Strip>
        </div>
      )}
      <Panel title={round && `Năm học ${round.year}`} flush>
        {error ? (
          <LoadError message={error} onRetry={reload} />
        ) : (
          <Table
            columns={adjusted ? [...COLUMNS, NOTE] : COLUMNS}
            rows={rows}
            rowKey={(row) => row.lecturer.id}
            loading={rounds.loading || table.loading}
            empty="Đợt báo cáo này chưa có số liệu thù lao"
            footer={total && ["Tổng", ...NUMBERS.map(({ key }) => digits(total[key])), ...(adjusted ? [""] : [])]}
          />
        )}
      </Panel>
    </>
  );
}
