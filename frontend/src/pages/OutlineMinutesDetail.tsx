import { useState } from "react";
import { useParams } from "react-router";
import { BackButton } from "../components/BackButton";
import { Choices } from "../components/Choices";
import { Field } from "../components/Field";
import { FormAside } from "../components/forms/FormAside";
import { FormNotices } from "../components/forms/FormNotices";
import { FormSheet, Section } from "../components/forms/FormSheet";
import { Meeting } from "../components/forms/Meeting";
import { SignSection } from "../components/forms/SignSection";
import { TextArea } from "../components/inputs";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { FormPaper } from "../components/paper/FormPaper";
import { Strip } from "../components/Strip";
import { useLoad } from "../hooks/useLoad";
import { isEditable, subjectOf } from "../model/form";
import { CONCLUSIONS, FAILED, type MinutesForm, resubmitNote } from "../model/outline";
import { get, post, put } from "../services/api";

const RESUBMIT = [
  { value: 1, label: resubmitNote(true) },
  { value: 0, label: resubmitNote(false) },
];

interface EditorProps {
  form: MinutesForm;
  path: string;
  onChange: (form: MinutesForm) => void;
}

function Editor({ form, path, onChange }: EditorProps) {
  const { content } = form;
  const [progress, setProgress] = useState(content.progress ?? "");
  const [titleOpinion, setTitleOpinion] = useState(content.title_opinion ?? "");
  const [contentOpinion, setContentOpinion] = useState(content.content_opinion ?? "");
  const [conclusion, setConclusion] = useState(content.conclusion);
  const [resubmit, setResubmit] = useState(content.allow_resubmit);
  const [checked, setChecked] = useState(false);
  const failed = conclusion === FAILED;
  const unanswered = failed && resubmit === null;
  const filled = [progress, titleOpinion, contentOpinion].every((text) => text.trim());
  const chair = content.members.find((item) => item.duty === "Chủ tịch")?.name;
  const need = (value: string, message: string) => (checked && !value.trim() ? message : undefined);

  async function save() {
    onChange(
      await put<MinutesForm>(path, {
        progress,
        title_opinion: titleOpinion,
        content_opinion: contentOpinion,
        conclusion,
        allow_resubmit: failed ? resubmit : null,
      }),
    );
  }

  return (
    <>
      <Section title="Tiến trình họp">
        <Field label="Ghi đầy đủ và chi tiết tiến trình buổi họp" error={need(progress, "Hãy nhập tiến trình họp.")}>
          <TextArea rows={7} value={progress} onChange={setProgress} />
        </Field>
      </Section>
      <Section title="Kết luận">
        <div className="space-y-5">
          <Field label="Về tên đề tài" error={need(titleOpinion, "Hãy nhập kết luận về tên đề tài.")}>
            <TextArea rows={2} value={titleOpinion} onChange={setTitleOpinion} />
          </Field>
          <Field label="Về nội dung" error={need(contentOpinion, "Hãy nhập kết luận về nội dung.")}>
            <TextArea rows={3} value={contentOpinion} onChange={setContentOpinion} />
          </Field>
          <Field label="Kết luận của hội đồng" error={checked && !conclusion ? "Hãy chọn một kết luận." : undefined}>
            <Choices label="Kết luận của hội đồng" options={CONCLUSIONS.map((value) => ({ value, label: value }))} value={conclusion} onChange={setConclusion} />
          </Field>
          {failed && (
            <Field label="Nộp lại đề cương" error={checked && unanswered ? "Hãy chọn có cho SV nộp lại đề cương hay không." : undefined}>
              <Choices label="Nộp lại đề cương" options={RESUBMIT} value={resubmit === null ? null : Number(resubmit)} onChange={(value) => setResubmit(value === 1)} />
            </Field>
          )}
        </div>
      </Section>
      <SignSection
        subject={subjectOf(form)}
        action="Gửi biên bản"
        title="Gửi biên bản này?"
        text={`Biên bản được chuyển tới Chủ tịch hội đồng ${chair ?? ""}. Bạn chỉ sửa được khi biên bản bị trả về.`}
        done="Đã gửi biên bản."
        valid={filled && Boolean(conclusion) && !unanswered}
        onCheck={() => setChecked(true)}
        onSave={save}
        onSend={async (signature) => {
          onChange(await post<MinutesForm>(`${path}/submit`, { signature }));
          window.scrollTo(0, 0);
        }}
      />
    </>
  );
}

export function OutlineMinutesDetail() {
  const { id } = useParams();
  const path = `outlines/${id}/minutes`;
  const loaded = useLoad(() => get<MinutesForm>(path), [id]);
  const [changed, setChanged] = useState<MinutesForm>();
  const form = changed ?? loaded.data;

  if (loaded.error || !form) {
    return <PageState title="Biên bản thông qua đề cương" error={loaded.error} onRetry={loaded.reload} />;
  }
  return (
    <>
      <PageHead
        title="Biên bản thông qua đề cương"
        note={`${form.code}, SV ${form.student.name}${form.content.hearing > 1 ? `, lần xét ${form.content.hearing}` : ""}`}
      >
        <BackButton to="/outline-minutes">Danh sách đề cương</BackButton>
      </PageHead>
      <div className="mb-5 space-y-3 empty:hidden">
        <FormNotices form={form} done="Biên bản đã được Chủ tịch hội đồng đồng ý." />
        {isEditable(form) && !form.content.meets_at && (
          <Strip tone="warn">Lần xét này chưa có lịch họp. Bạn lưu nháp được, nhưng chỉ gửi được khi Quản trị đã đặt lịch họp.</Strip>
        )}
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
        {isEditable(form) ? (
          <FormSheet form={form}>
            <Meeting form={form} />
            <Editor key={form.status} form={form} path={path} onChange={setChanged} />
          </FormSheet>
        ) : (
          <FormPaper form={form} />
        )}
        <FormAside form={form} attached={!isEditable(form)} />
      </div>
    </>
  );
}
