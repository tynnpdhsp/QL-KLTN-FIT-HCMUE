import { useNavigate, useParams } from "react-router";
import { Button } from "../components/Button";
import { FormAside } from "../components/forms/FormAside";
import { FormContent } from "../components/forms/FormContent";
import { FormSheet } from "../components/forms/FormSheet";
import { OpinionForm } from "../components/forms/OpinionForm";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { useLoad } from "../hooks/useLoad";
import type { FormDetail } from "../model/form";
import { get } from "../services/api";
import { dateTime } from "../utils/format";

export function ApprovalDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const loaded = useLoad(() => get<FormDetail>(`forms/${id}`), [id]);
  const form = loaded.data;

  if (loaded.error) {
    return (
      <Panel flush>
        <LoadError message={loaded.error} onRetry={loaded.reload} />
      </Panel>
    );
  }
  if (!form) {
    return null;
  }
  return (
    <>
      <PageHead title={form.title} note={`${form.code}, gửi lúc ${dateTime(form.submitted_at)}`}>
        <Button to="/approvals">Danh sách mẫu</Button>
      </PageHead>
      <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
        <FormSheet form={form}>
          <FormContent form={form} />
        </FormSheet>
        <FormAside form={form}>
          {form.can_approve && (
            <Panel title="Ý kiến của bạn">
              <OpinionForm form={form} onDone={() => void navigate("/approvals")} />
            </Panel>
          )}
        </FormAside>
      </div>
    </>
  );
}
