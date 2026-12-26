import { Plus } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { CouncilForm } from "../components/councils/CouncilForm";
import { OutlineDialog } from "../components/councils/OutlineDialog";
import { Select } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { SearchBox } from "../components/SearchBox";
import { Cell, type Column, Table } from "../components/Table";
import { Tabs } from "../components/Tabs";
import { StatusTag } from "../components/Tag";
import { useListView } from "../hooks/useListView";
import { type Loaded, useLoad } from "../hooks/useLoad";
import { byUrgency, type Council, councilStatus, type OutlineRow } from "../model/council";
import { get } from "../services/api";
import { dateTime } from "../utils/format";
import { matches } from "../utils/search";

function When({ at, place }: { at: string | null; place: string | null }) {
  return (
    <div className="text-right tabular-nums sm:text-center">
      {dateTime(at) || "–"}
      {at && place && <div className="text-[15px] text-soft">{place}</div>}
    </div>
  );
}

const COUNCILS: Column<Council>[] = [
  {
    title: "Hội đồng",
    render: (row) => <Cell title={`Hội đồng ${row.number}`} note={row.members.map((item) => `${item.duty} ${item.name}`).join(", ")} />,
  },
  { title: "Lịch họp", align: "center", width: "20%", render: (row) => <When at={row.meets_at} place={row.place} /> },
  { title: "Đề cương", align: "center", width: "13%", render: (row) => <span className="tabular-nums">{row.outlines}</span> },
  { title: "Trạng thái", align: "center", width: "17%", render: (row) => <StatusTag status={councilStatus(row)} /> },
];

const OUTLINES: Column<OutlineRow>[] = [
  { title: "SV", render: (row) => <Cell title={row.student} note={row.topic} /> },
  { title: "Hội đồng", align: "center", width: "15%", render: (row) => (row.council ? `Hội đồng ${row.council}` : "–") },
  { title: "Lịch họp", align: "center", width: "18%", render: (row) => <When at={row.meets_at} place={row.place} /> },
  { title: "Trạng thái", align: "center", width: "19%", render: (row) => <StatusTag status={row.stage} /> },
];

function Outlines({ outlines, councils }: { outlines: Loaded<OutlineRow[]>; councils: Loaded<Council[]> }) {
  const [query, setQuery] = useState("");
  const [stage, setStage] = useState<string | null>(null);
  const [opened, setOpened] = useState<OutlineRow>();
  const all = (outlines.data ?? []).toSorted(byUrgency);
  const stages = [...new Set(all.map((row) => row.stage))];
  const rows = all.filter((row) => (!stage || row.stage === stage) && matches(`${row.student} ${row.code} ${row.topic}`, query));

  return (
    <Panel
      extra={
        <div className="flex w-full flex-wrap items-center gap-3 pb-3">
          <div className="w-full sm:mr-auto sm:w-96">
            <SearchBox label="Tìm tên, mã số SV hoặc đề tài" value={query} onChange={setQuery} />
          </div>
          <div className="w-full sm:w-60">
            <Select label="Trạng thái" options={stages.map((value) => ({ value, label: value }))} value={stage} onChange={setStage} placeholder="Mọi trạng thái" />
          </div>
        </div>
      }
      flush
    >
      <Table
        key={`${stage} ${query}`}
        columns={OUTLINES}
        rows={rows}
        loading={outlines.loading}
        empty={all.length > 0 ? "Không tìm thấy đề cương phù hợp" : "Chưa có SV nào nộp đề cương"}
        onOpen={setOpened}
      />
      {opened && (
        <OutlineDialog
          row={opened}
          councils={councils.data ?? []}
          onClose={() => setOpened(undefined)}
          onDone={() => {
            outlines.reload();
            councils.reload();
          }}
        />
      )}
    </Panel>
  );
}

export function OutlineCouncils() {
  const me = useMe();
  const navigate = useNavigate();
  const councils = useLoad(() => get<Council[]>("outline-councils"), []);
  const outlines = useLoad(() => get<OutlineRow[]>("outlines"), []);
  const { view, show, open } = useListView("/outline-councils", { tab: "councils" as "councils" | "outlines", page: 1 });
  const [creating, setCreating] = useState(false);
  const error = councils.error ?? outlines.error;

  return (
    <>
      <PageHead title="Hội đồng thông qua đề cương" note={me.period ? `Năm học ${me.period.year}` : undefined}>
        {!error && (
          <Button kind="primary" icon={<Plus />} onClick={() => setCreating(true)}>
            Lập hội đồng
          </Button>
        )}
      </PageHead>
      {error ? (
        <LoadError
          message={error}
          onRetry={() => {
            councils.reload();
            outlines.reload();
          }}
        />
      ) : (
        <>
          <div className="mb-5 border-b border-line-soft">
            <Tabs
              label="Hội đồng hoặc đề cương"
              items={[
                { value: "councils", label: "Hội đồng", count: councils.data?.length },
                { value: "outlines", label: "Đề cương đã nộp", count: outlines.data?.length },
              ]}
              value={view.tab}
              onChange={(tab) => show({ tab })}
            />
          </div>
          {view.tab === "councils" ? (
            <Table
              columns={COUNCILS}
              rows={councils.data ?? []}
              loading={councils.loading}
              empty="Đợt này chưa có hội đồng thông qua đề cương nào"
              page={view.page}
              onPage={(page) => show({ page })}
              onOpen={(row) => open(row.id)}
            />
          ) : (
            <Outlines outlines={outlines} councils={councils} />
          )}
        </>
      )}
      {creating && <CouncilForm onClose={() => setCreating(false)} onDone={(council) => void navigate(`/outline-councils/${council.id}`)} />}
    </>
  );
}
