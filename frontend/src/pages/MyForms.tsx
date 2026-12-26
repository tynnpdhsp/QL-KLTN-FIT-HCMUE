import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { Steps } from "../components/Steps";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { isEditable, type SentForm, waitingLevel } from "../model/form";
import { get } from "../services/api";
import { dateTime } from "../utils/format";

function progressOf(form: SentForm): string {
  if (form.waiting_since) {
    return `Chờ ${waitingLevel(form)} từ ${dateTime(form.waiting_since)}.`;
  }
  if (form.status === "Nháp") {
    return "Bạn đã rút biểu mẫu về và chưa gửi lại.";
  }
  return form.status === "Không đồng ý" ? "Bạn sửa theo ý kiến rồi gửi lại." : "";
}

function Sent({ form }: { form: SentForm }) {
  const editable = isEditable(form);
  return (
    <Panel
      title={form.name}
      extra={
        <div className="flex items-center gap-4 pb-2">
          <StatusTag status={form.status} />
          <Button kind={editable ? "primary" : "default"} to={form.page}>
            {editable ? "Sửa và gửi lại" : "Mở biểu mẫu"}
          </Button>
        </div>
      }
      flush
    >
      <p className="py-3.5 text-pretty">
        <span className="text-soft">
          {form.code}, gửi lúc {dateTime(form.submitted_at)}.
        </span>{" "}
        {progressOf(form)}
      </p>
      {form.status !== "Nháp" && <Steps steps={form.levels} wide />}
    </Panel>
  );
}

export function MyForms() {
  const me = useMe();
  const forms = useLoad(() => get<SentForm[]>("forms/mine"), []);
  const note = me.period ? `Năm học ${me.period.year}` : undefined;

  if (forms.error || !forms.data) {
    return <PageState title="Biểu mẫu đã gửi" note={note} error={forms.error} onRetry={forms.reload} />;
  }
  return (
    <>
      <PageHead title="Biểu mẫu đã gửi" note={note} />
      {forms.data.length === 0 ? (
        <Panel>
          <div className="flex flex-col items-center gap-4 py-8 text-center">
            <p className="text-soft">Bạn chưa gửi biểu mẫu nào.</p>
            <Button kind="primary" to="/registration">
              Mở phiếu đăng ký
            </Button>
          </div>
        </Panel>
      ) : (
        <div className="space-y-10">
          {forms.data.map((form) => (
            <Sent key={form.id} form={form} />
          ))}
        </div>
      )}
    </>
  );
}
