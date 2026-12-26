import { useState } from "react";
import { useNavigate, useParams } from "react-router";
import { useMe } from "../app/session";
import { BackButton } from "../components/BackButton";
import { FormAside } from "../components/forms/FormAside";
import { OpinionForm } from "../components/forms/OpinionForm";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { FormPaper } from "../components/paper/FormPaper";
import { draftOf } from "../components/paper/signers";
import { useLoad } from "../hooks/useLoad";
import { type FormDetail, isRegistration, type Opinion, waitingLevel } from "../model/form";
import { get } from "../services/api";
import { dateTime } from "../utils/format";

function firstOpinion(form: FormDetail): Opinion {
  const guiding = isRegistration(form) && waitingLevel(form) === "GVHD chính" ? form.content.guiding : null;
  return { agree: true, comment: "", signature: null, capable: guiding?.capable ?? false, invited: guiding?.invited ?? null };
}

function Approval({ form }: { form: FormDetail }) {
  const me = useMe();
  const navigate = useNavigate();
  const [opinion, setOpinion] = useState(() => firstOpinion(form));
  return (
    <>
      <PageHead title={form.title} note={`${form.code}, gửi lúc ${dateTime(form.submitted_at)}`}>
        <BackButton to="/approvals">Danh sách biểu mẫu</BackButton>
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

export function ApprovalDetail() {
  const { id } = useParams();
  const { data: form, error, reload } = useLoad(() => get<FormDetail>(`forms/${id}`), [id]);
  if (error || !form) {
    return <PageState title="Xác nhận biểu mẫu" error={error} onRetry={reload} />;
  }
  return <Approval key={form.id} form={form} />;
}
