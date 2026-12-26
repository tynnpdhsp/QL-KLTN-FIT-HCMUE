import { Plus } from "lucide-react";
import { useState } from "react";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { PlanPanel } from "../components/reports/PlanPanel";
import { type ReportDraft, ReportForm } from "../components/reports/ReportForm";
import { ReportList } from "../components/reports/ReportList";
import { useLoad } from "../hooks/useLoad";
import type { StudentProgress } from "../model/progress";
import { get } from "../services/api";

export function MyProgress() {
  const me = useMe();
  const loaded = useLoad(() => get<StudentProgress | null>("progress/mine"), []);
  const [changed, setChanged] = useState<StudentProgress>();
  const [draft, setDraft] = useState<ReportDraft>();
  const [writing, setWriting] = useState(false);
  const progress = changed ?? loaded.data;
  const note = me.period ? `Năm học ${me.period.year}` : undefined;

  if (loaded.error || progress === undefined) {
    return <PageState title="Báo cáo tiến độ" note={note} error={loaded.error} onRetry={loaded.reload} />;
  }
  if (progress === null) {
    return (
      <>
        <PageHead title="Báo cáo tiến độ" note={note} />
        <Panel>
          <div className="flex flex-col items-center gap-4 py-8 text-center">
            <p className="text-balance text-soft">Bạn gửi báo cáo tiến độ sau khi phiếu đăng ký được BCN Khoa đồng ý.</p>
            <Button kind="primary" to="/registration">
              Xem phiếu đăng ký
            </Button>
          </div>
        </Panel>
      </>
    );
  }
  const current = draft ?? { work_done: "", problems: "", task_ids: progress.reports[0]?.task_ids ?? [], files: [] };
  return (
    <>
      <PageHead title="Báo cáo tiến độ" note={note}>
        <Button kind="primary" icon={<Plus />} onClick={() => setWriting(true)}>
          Gửi báo cáo mới
        </Button>
      </PageHead>
      <div className="grid items-start gap-x-10 gap-y-7 lg:grid-cols-[2fr_1fr]">
        <Panel title="Báo cáo đã gửi" flush>
          {progress.reports.length > 0 ? (
            <ReportList progress={progress} />
          ) : (
            <p className="py-10 text-center text-balance text-soft">Bạn chưa gửi báo cáo nào. SV thường báo cáo một hoặc hai tuần một lần.</p>
          )}
        </Panel>
        <PlanPanel progress={progress} empty="Kế hoạch lấy từ đề cương của bạn, sau khi BCN Khoa đồng ý đề cương." />
      </div>
      {writing && (
        <ReportForm
          progress={progress}
          draft={current}
          onChange={setDraft}
          onClose={() => setWriting(false)}
          onDone={(saved) => {
            setChanged(saved);
            setDraft(undefined);
            setWriting(false);
          }}
        />
      )}
    </>
  );
}
