import { Pencil } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";
import { BackButton } from "../components/BackButton";
import { Button } from "../components/Button";
import { Choices } from "../components/Choices";
import { FactStrip } from "../components/FactStrip";
import { Field } from "../components/Field";
import { FormAside } from "../components/forms/FormAside";
import { Section } from "../components/forms/FormSheet";
import { SignSection } from "../components/forms/SignSection";
import { OutlineFiles } from "../components/forms/SourceFiles";
import { TextArea } from "../components/inputs";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { FormPaper } from "../components/paper/FormPaper";
import { Strip } from "../components/Strip";
import { useLoad } from "../hooks/useLoad";
import { subjectOf, together } from "../model/form";
import { CONCLUSIONS, CRITERIA, type ReviewForm } from "../model/outline";
import { get, post, put } from "../services/api";
import { dateTime } from "../utils/format";

function OutlineFacts({ form }: { form: ReviewForm }) {
  const { student, topic, supervisors, content } = form;
  const { outline_id, hearing, meets_at, place } = content;
  return (
    <Section title="Đề cương">
      <FactStrip
        items={[
          { label: "Tên đề tài", value: <span className="font-medium">{topic.title}</span>, wide: true },
          { label: "SV", value: student.name },
          { label: "Mã số SV", value: student.code },
          { label: "Ngành", value: student.major },
          { label: "GVHD", value: together(supervisors.map((item) => item.name)) },
          { label: "Lịch họp", value: dateTime(meets_at) },
          { label: "Địa điểm", value: place },
          { label: "Tệp", value: <OutlineFiles outline={outline_id} hearing={hearing} />, wide: true },
        ]}
      />
    </Section>
  );
}

interface EditorProps {
  form: ReviewForm;
  path: string;
  signed: boolean;
  onChange: (form: ReviewForm) => void;
}

function Editor({ form, path, signed, onChange }: EditorProps) {
  const { content } = form;
  const [remarks, setRemarks] = useState(content.remarks);
  const [other, setOther] = useState(content.other ?? "");
  const [titleOpinion, setTitleOpinion] = useState(content.title_opinion ?? "");
  const [conclusion, setConclusion] = useState(content.conclusion);
  const [checked, setChecked] = useState(false);
  const body = { remarks, other, title_opinion: titleOpinion, conclusion };
  const filled = [...remarks, titleOpinion].every((text) => text.trim());
  const need = (value: string, message: string) => (checked && !value.trim() ? message : undefined);

  async function save() {
    onChange(await put<ReviewForm>(path, body));
  }

  return (
    <>
      <Section title="Nhận xét về nội dung đề cương">
        <div className="space-y-5">
          {CRITERIA.map((item, index) => (
            <Field key={item} label={`1.${index + 1}. ${item}`} error={need(remarks[index] ?? "", "Hãy nhập nhận xét cho mục này.")}>
              <TextArea rows={1} value={remarks[index] ?? ""} onChange={(text) => setRemarks(remarks.map((old, place) => (place === index ? text : old)))} />
            </Field>
          ))}
          <Field label="2. Những ý kiến khác" hint="Không bắt buộc.">
            <TextArea rows={2} value={other} onChange={setOther} />
          </Field>
        </div>
      </Section>
      <Section title="Kết luận">
        <div className="space-y-5">
          <Field label="3.1. Về tên đề tài" error={need(titleOpinion, "Hãy nhập kết luận về tên đề tài.")}>
            <TextArea rows={1} value={titleOpinion} onChange={setTitleOpinion} />
          </Field>
          <Field label="3.2. Về nội dung" error={checked && !conclusion ? "Hãy chọn một kết luận." : undefined}>
            <Choices label="Về nội dung" options={CONCLUSIONS.map((value) => ({ value, label: value }))} value={conclusion} onChange={setConclusion} />
          </Field>
        </div>
      </Section>
      <SignSection
        subject={subjectOf(form)}
        action={signed ? "Ký lại phiếu" : "Ký phiếu"}
        title={signed ? "Ký lại phiếu nhận xét này?" : "Ký phiếu nhận xét này?"}
        text="Thành viên hội đồng và GVHD xem được phiếu ngay. SV xem được sau khi Chủ tịch đồng ý biên bản. Trước lúc đó bạn vẫn sửa và ký lại được."
        done="Đã ký phiếu nhận xét."
        valid={filled && Boolean(conclusion)}
        onCheck={() => setChecked(true)}
        onSave={signed ? undefined : save}
        onSend={async (signature) => {
          onChange(await post<ReviewForm>(`${path}/sign`, { ...body, signature }));
          window.scrollTo(0, 0);
        }}
      />
    </>
  );
}

export function OutlineReviewDetail() {
  const { id } = useParams();
  const path = `outlines/${id}/review`;
  const loaded = useLoad(() => get<ReviewForm>(path), [id]);
  const [changed, setChanged] = useState<ReviewForm>();
  const [editing, setEditing] = useState(false);
  const form = changed ?? loaded.data;

  if (loaded.error || !form) {
    return <PageState title="Phiếu nhận xét đề cương" error={loaded.error} onRetry={loaded.reload} />;
  }
  const { open, hearing } = form.content;
  const signed = form.status === "Hoàn thành";
  const writing = open && (!signed || editing);
  return (
    <>
      <PageHead title="Phiếu nhận xét đề cương" note={`${form.code}, SV ${form.student.name}${hearing > 1 ? `, lần xét ${hearing}` : ""}`}>
        <BackButton to="/outline-reviews">Danh sách đề cương</BackButton>
        {open && signed && !editing && (
          <Button kind="primary" icon={<Pencil />} onClick={() => setEditing(true)}>
            Sửa phiếu
          </Button>
        )}
      </PageHead>
      <div className="mb-5 space-y-3 empty:hidden">
        {signed && open && !editing && <Strip tone="ok">Bạn đã ký phiếu. Bạn sửa và ký lại được cho tới khi Chủ tịch đồng ý biên bản.</Strip>}
        {signed && editing && <Strip tone="warn">Bạn đang sửa phiếu đã ký. Người khác vẫn thấy bản cũ cho tới khi bạn ký lại.</Strip>}
        {!open && <Strip>Hội đồng đã có kết luận về đề cương này nên không sửa được phiếu nhận xét.</Strip>}
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
        {writing ? (
          <div className="min-w-0 rounded-panel border border-line-soft">
            <OutlineFacts form={form} />
            <Editor
              form={form}
              path={path}
              signed={signed}
              onChange={(next) => {
                setChanged(next);
                setEditing(false);
              }}
            />
          </div>
        ) : signed ? (
          <FormPaper form={form} />
        ) : (
          <Strip tone="warn">Bạn không ký phiếu nhận xét trước khi Chủ tịch đồng ý biên bản.</Strip>
        )}
        <FormAside form={form} attached={!writing} />
      </div>
    </>
  );
}
