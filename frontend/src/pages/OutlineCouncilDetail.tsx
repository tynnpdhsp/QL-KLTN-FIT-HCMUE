import { CalendarClock, Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";
import { useMe } from "../app/session";
import { BackButton } from "../components/BackButton";
import { Button } from "../components/Button";
import { AssignOutlines } from "../components/councils/AssignOutlines";
import { CouncilForm } from "../components/councils/CouncilForm";
import { MeetingForm } from "../components/councils/MeetingForm";
import { OutlineDialog } from "../components/councils/OutlineDialog";
import { FactRows } from "../components/FactRows";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { Strip } from "../components/Strip";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { type CouncilDetail, councilStatus, type OutlineRow } from "../model/council";
import { get } from "../services/api";
import { dateTime } from "../utils/format";

const COLUMNS: Column<OutlineRow>[] = [
  { title: "SV", render: (row) => <Cell title={row.student} note={row.topic} /> },
  { title: "GVHD", width: "26%", render: (row) => <span className="text-right sm:text-left">{row.guides.join("; ")}</span> },
  { title: "Trạng thái", align: "center", width: "25%", render: (row) => <StatusTag status={row.stage} /> },
];

export function OutlineCouncilDetail() {
  const { id } = useParams();
  const me = useMe();
  const loaded = useLoad(() => get<CouncilDetail>(`outline-councils/${id}`), [id]);
  const [changed, setChanged] = useState<CouncilDetail>();
  const [dialog, setDialog] = useState<"members" | "meeting" | "assign">();
  const [opened, setOpened] = useState<OutlineRow>();
  const council = changed?.id === Number(id) ? changed : loaded.data;

  if (loaded.error || !council) {
    return <PageState title="Hội đồng thông qua đề cương" error={loaded.error} onRetry={loaded.reload} />;
  }
  const { number, meets_at, place, met, members, rows, unscheduled } = council;
  const close = () => setDialog(undefined);
  const keep = (next: CouncilDetail) => {
    setChanged(next);
    close();
  };
  return (
    <>
      <PageHead title={`Hội đồng ${number}`} note={`Hội đồng thông qua đề cương, năm học ${me.period?.year}`}>
        <BackButton to="/outline-councils">Danh sách hội đồng</BackButton>
      </PageHead>
      {met && unscheduled > 0 && (
        <div className="mb-5">
          <Strip tone="warn">Hội đồng có {unscheduled} đề cương nộp lại. Hãy đặt lịch họp mới để hội đồng xét lại.</Strip>
        </div>
      )}
      <div className="grid items-start gap-x-10 gap-y-9 lg:grid-cols-[2fr_1fr]">
        <Panel
          title={rows.length > 0 ? `${rows.length} đề cương` : "Đề cương"}
          extra={
            <div className="pb-2">
              <Button kind="primary" icon={<Plus />} onClick={() => setDialog("assign")}>
                Gán đề cương
              </Button>
            </div>
          }
          flush
        >
          <Table columns={COLUMNS} rows={rows} empty="Hội đồng chưa có đề cương nào" onOpen={setOpened} />
        </Panel>
        <div className="space-y-9">
          <Panel
            title="Lịch họp"
            extra={
              <div className="pb-2">
                <Button icon={<CalendarClock />} onClick={() => setDialog("meeting")}>
                  {meets_at ? "Đổi lịch" : "Đặt lịch"}
                </Button>
              </div>
            }
            flush
          >
            <FactRows
              items={[
                { label: "Thời gian", value: dateTime(meets_at) },
                { label: "Địa điểm", value: place },
                { label: "Trạng thái", value: <StatusTag status={councilStatus(council)} /> },
              ]}
            />
          </Panel>
          <Panel
            title="Thành viên"
            extra={
              !met && (
                <div className="pb-2">
                  <Button icon={<Pencil />} onClick={() => setDialog("members")}>
                    Sửa
                  </Button>
                </div>
              )
            }
            flush
          >
            <FactRows items={members.map((item) => ({ label: item.duty, value: item.name }))} />
            {met && <p className="pt-3 text-[15px] text-soft">Hội đồng đã họp nên không sửa được thành viên.</p>}
          </Panel>
        </div>
      </div>
      {dialog === "members" && <CouncilForm council={council} onClose={close} onDone={keep} />}
      {dialog === "meeting" && <MeetingForm council={council} onClose={close} onDone={keep} />}
      {dialog === "assign" && <AssignOutlines council={council} onClose={close} onDone={keep} />}
      {opened && (
        <OutlineDialog
          row={opened}
          councils={[council]}
          onClose={() => setOpened(undefined)}
          onDone={() => {
            setChanged(undefined);
            loaded.reload();
          }}
        />
      )}
    </>
  );
}
