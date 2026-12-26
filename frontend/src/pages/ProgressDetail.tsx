import { useState } from "react";
import { useParams } from "react-router";
import { BackButton } from "../components/BackButton";
import { Button } from "../components/Button";
import { FactStrip } from "../components/FactStrip";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { CommentBox } from "../components/reports/CommentBox";
import { PlanPanel } from "../components/reports/PlanPanel";
import { ReportList } from "../components/reports/ReportList";
import { useLoad } from "../hooks/useLoad";
import type { StudentProgress } from "../model/progress";
import { get } from "../services/api";

export function ProgressDetail() {
  const { id } = useParams();
  const loaded = useLoad(() => get<StudentProgress>(`progress/${id}`), [id]);
  const [changed, setChanged] = useState<StudentProgress>();
  const progress = changed ?? loaded.data;
  if (loaded.error || !progress) {
    return <PageState title="Tiến độ của SV" error={loaded.error} onRetry={loaded.reload} />;
  }
  return (
    <>
      <PageHead title={progress.name} note={`${progress.code}, ${progress.step.toLowerCase()}`}>
        <BackButton to="/progress">Danh sách SV</BackButton>
      </PageHead>
      <div className="grid items-start gap-x-10 gap-y-7 lg:grid-cols-[2fr_1fr]">
        <Panel title="Báo cáo tiến độ" flush>
          {progress.reports.length > 0 ? (
            <ReportList
              progress={progress}
              action={progress.can_comment ? (report) => <CommentBox report={report} onDone={setChanged} /> : undefined}
            />
          ) : (
            <p className="py-10 text-center text-soft">SV chưa gửi báo cáo nào.</p>
          )}
        </Panel>
        <div className="space-y-5">
          <PlanPanel progress={progress} empty="SV chưa có kế hoạch. Kế hoạch lấy từ đề cương đã được BCN Khoa đồng ý." />
          <Panel title="Đề tài" extra={progress.outline_id && <Button to={`/approvals/${progress.outline_id}`}>Mở đề cương</Button>}>
            <FactStrip
              items={[
                { label: "Tên đề tài", value: progress.topic, wide: true },
                ...progress.guides.map((guide) => ({ label: guide.role, value: guide.name, wide: true })),
              ]}
            />
          </Panel>
        </div>
      </div>
    </>
  );
}
