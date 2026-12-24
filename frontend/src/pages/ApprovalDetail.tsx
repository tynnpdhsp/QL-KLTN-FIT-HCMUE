import { useState } from "react";
import { useNavigate, useParams } from "react-router";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { FormAside } from "../components/forms/FormAside";
import { OpinionForm } from "../components/forms/OpinionForm";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { FormPaper } from "../components/paper/FormPaper";
import { draftOf } from "../components/paper/signers";
import { useLoad } from "../hooks/useLoad";
import type { FormDetail, Opinion } from "../model/form";
import { get } from "../services/api";
import { dateTime } from "../utils/format";

export function ApprovalDetail() {
  const { id } = useParams();
  const me = useMe();
  const navigate = useNavigate();
  const [opinion, setOpinion] = useState<Opinion>({ agree: true, comment: "", signature: null });
  const loaded = useLoad(() => get<FormDetail>(`forms/${id}`), [id]);
  const form = loaded.data;

  if (loaded.error || !form) {
    return <PageState title="Mẫu chờ xác nhận" error={loaded.error} onRetry={loaded.reload} />;
  }
  return (
    <>
      <PageHead title={form.title} note={`${form.code}, gửi lúc ${dateTime(form.submitted_at)}`}>
        <Button to="/approvals">Danh sách mẫu</Button>
      </PageHead>
      <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
        <FormPaper form={form} draft={form.can_approve ? draftOf(opinion, me.name) : undefined} />
        <FormAside form={form} attached>
          {form.can_approve && (
            <Panel title="Ý kiến của bạn">
              <OpinionForm form={form} opinion={opinion} onChange={setOpinion} onDone={() => void navigate("/approvals")} />
            </Panel>
          )}
        </FormAside>
      </div>
    </>
  );
}
