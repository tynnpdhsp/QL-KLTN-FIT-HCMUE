import { Check } from "lucide-react";
import { type ReactNode, useRef, useState } from "react";
import { doneText, type PlannedTask, type ProgressReport, type StudentProgress, weekOf } from "../../model/progress";
import { date, daysAgo } from "../../utils/format";
import { FileLink } from "../files";
import { Linked } from "../Linked";
import { Pager } from "../Pager";

const SIZE = 10;

function Part({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <p className="text-[15px] text-soft">{label}</p>
      <div className="mt-0.5 break-words whitespace-pre-line">{children}</div>
    </div>
  );
}

function Tasks({ tasks }: { tasks: PlannedTask[] }) {
  return (
    <ul className="space-y-1 whitespace-normal">
      {tasks.map((task) => (
        <li key={task.id} className="flex gap-2">
          <Check className="mt-1 size-4 shrink-0 text-primary" />
          <span>
            <span className="text-soft">{weekOf(task)}:</span> {task.task}
          </span>
        </li>
      ))}
    </ul>
  );
}

function DoneTasks({ plan, report, before }: { plan: PlannedTask[]; report: ProgressReport; before?: ProgressReport }) {
  const done = plan.filter((task) => report.task_ids.includes(task.id));
  const earlier = before?.task_ids ?? [];
  const fresh = done.filter((task) => !earlier.includes(task.id));
  const undone = plan.filter((task) => earlier.includes(task.id) && !report.task_ids.includes(task.id));
  return (
    <>
      {fresh.length > 0 && (
        <Part label="Công việc vừa xong">
          <Tasks tasks={fresh} />
        </Part>
      )}
      {undone.length > 0 && <Part label="Bỏ đánh dấu đã xong">{undone.map((task) => task.task).join("\n")}</Part>}
      {done.length > fresh.length && (
        <details>
          <summary className="w-fit text-link hover:underline">Xem cả {done.length} công việc đã xong</summary>
          <div className="mt-2">
            <Tasks tasks={done} />
          </div>
        </details>
      )}
    </>
  );
}

interface EntryProps {
  progress: StudentProgress;
  report: ProgressReport;
  before?: ProgressReport;
  children?: ReactNode;
}

function Entry({ progress, report, before, children }: EntryProps) {
  const { percent, task_ids, files, comments } = report;
  return (
    <li className="space-y-3.5 border-b border-line-soft py-5 last:border-b-0">
      <div className="flex flex-wrap items-baseline justify-between gap-x-5 gap-y-1">
        <h3 className="font-semibold">
          Báo cáo ngày {date(report.sent_on)}
          <span className="ml-2 text-[15px] font-normal text-soft">{daysAgo(report.sent_on)}</span>
        </h3>
        <p className="text-soft">
          {percent === null ? (
            "Chưa có kế hoạch để tính tiến độ"
          ) : (
            <>
              <span className="font-semibold text-ink tabular-nums">{percent}%</span>, {doneText(task_ids.length, progress.plan.length)}
            </>
          )}
        </p>
      </div>
      <Part label="Nội dung đã làm">
        <Linked text={report.work_done} />
      </Part>
      {report.problems && (
        <Part label="Vấn đề gặp phải">
          <Linked text={report.problems} />
        </Part>
      )}
      <DoneTasks plan={progress.plan} report={report} before={before} />
      {files.length > 0 && (
        <Part label="Tệp đính kèm">
          <ul className="flex flex-wrap gap-x-6 gap-y-1 whitespace-normal">
            {files.map((file) => (
              <li key={file.id} className="min-w-0 max-w-full">
                <FileLink href={`progress/reports/${report.id}/files/${file.id}`} name={file.name} />
              </li>
            ))}
          </ul>
        </Part>
      )}
      {comments.map((item) => (
        <div key={item.lecturer_id} className="rounded-control bg-page px-4 py-3">
          <Part label={`${item.name} góp ý`}>
            <Linked text={item.text} />
          </Part>
        </div>
      ))}
      {children}
    </li>
  );
}

interface Props {
  progress: StudentProgress;
  action?: (report: ProgressReport) => ReactNode;
}

export function ReportList({ progress, action }: Props) {
  const { reports } = progress;
  const [page, setPage] = useState(1);
  const top = useRef<HTMLDivElement>(null);
  const last = Math.max(1, Math.ceil(reports.length / SIZE));
  const start = (Math.min(page, last) - 1) * SIZE;

  function turn(next: number) {
    setPage(next);
    top.current?.scrollIntoView({ block: "nearest" });
  }

  return (
    <>
      <div ref={top} className="scroll-mt-24" />
      <ul>
        {reports.slice(start, start + SIZE).map((report, index) => (
          <Entry key={report.id} progress={progress} report={report} before={reports[start + index + 1]}>
            {action?.(report)}
          </Entry>
        ))}
      </ul>
      {last > 1 && <Pager page={Math.min(page, last)} last={last} size={SIZE} total={reports.length} unit="Báo cáo" onChange={turn} />}
    </>
  );
}
