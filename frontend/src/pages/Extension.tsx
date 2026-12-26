import { useState } from "react";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { FactStrip } from "../components/FactStrip";
import { Field } from "../components/Field";
import { FormAside } from "../components/forms/FormAside";
import { FormNotices } from "../components/forms/FormNotices";
import { FormSheet, Section } from "../components/forms/FormSheet";
import { SignSection } from "../components/forms/SignSection";
import { WithdrawButton } from "../components/forms/WithdrawButton";
import { TextArea } from "../components/inputs";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { FormPaper } from "../components/paper/FormPaper";
import { useLoad } from "../hooks/useLoad";
import type { ExtensionForm, ExtensionState } from "../model/extension";
import { isEditable, subjectOf } from "../model/form";
import { get, post, put } from "../services/api";
import { date, dateTime } from "../utils/format";

const TITLE = "Đơn gia hạn";

interface EditorProps {
  form: ExtensionForm;
  onChange: (form: ExtensionForm) => void;
}

function Editor({ form, onChange }: EditorProps) {
  const { content } = form;
  const [reason, setReason] = useState(content.reason ?? "");
  const [checked, setChecked] = useState(false);
  const missing = reason.trim() ? undefined : "Hãy nhập lý do gia hạn.";
  return (
    <>
      <Section title="Nội dung xin gia hạn">
        <div className="space-y-5">
          <FactStrip
            items={[
              { label: "Gia hạn thêm", value: `${content.months} tháng` },
              { label: "Đến hết ngày", value: date(content.until) },
              { label: "Báo cáo khóa luận vào", value: "Đợt báo cáo 2" },
            ]}
          />
          <Field label="Lý do gia hạn" error={checked ? missing : undefined}>
            <TextArea rows={5} value={reason} onChange={setReason} />
          </Field>
        </div>
      </Section>
      <SignSection
        subject={subjectOf(form)}
        action="Gửi đơn"
        title="Gửi đơn gia hạn này?"
        text={`Đơn được chuyển tới ${form.supervisors[0]?.name}. BCN Khoa đồng ý thì bạn chuyển sang đợt báo cáo 2 và không nộp ở đợt báo cáo 1 nữa.`}
        done="Đã gửi đơn gia hạn."
        valid={!missing}
        onCheck={() => setChecked(true)}
        onSave={async () => onChange(await put<ExtensionForm>("extensions/mine", { reason }))}
        onSend={async (signature) => {
          onChange(await post<ExtensionForm>("extensions/mine/submit", { signature }));
          window.scrollTo(0, 0);
        }}
      />
    </>
  );
}

function Closed({ text }: { text: string }) {
  return (
    <Panel>
      <div className="flex flex-col items-center gap-4 py-8 text-center">
        <p className="text-balance text-soft">{text}</p>
        <Button kind="primary" to="/">
          Về Trang chủ
        </Button>
      </div>
    </Panel>
  );
}

export function Extension() {
  const me = useMe();
  const loaded = useLoad(() => get<ExtensionState>("extensions/mine"), []);
  const [changed, setChanged] = useState<ExtensionForm>();
  const form = changed ?? loaded.data?.form;
  const note = me.period ? `Mẫu 1.2, năm học ${me.period.year}` : undefined;

  if (loaded.error || !loaded.data) {
    return <PageState title={TITLE} note={note} error={loaded.error} onRetry={loaded.reload} />;
  }
  const deadline = form?.content.deadline;
  const late = deadline?.locked ? `Đã qua hạn nộp đơn gia hạn lúc ${dateTime(deadline.due_at)}.` : undefined;
  if (!form || (late && form.id === null)) {
    return (
      <>
        <PageHead title={TITLE} note={note} />
        <Closed text={loaded.data.refusal ?? late ?? ""} />
      </>
    );
  }
  const open = isEditable(form) && !late;
  const { course, class_name, program } = form.student;
  const study = [
    { label: "Khóa", value: course },
    { label: "Lớp", value: class_name },
    { label: "Hệ đào tạo", value: program },
  ];
  return (
    <>
      <PageHead title={TITLE} note={note}>
        {form.can_withdraw && (
          <WithdrawButton form={form} what="đơn" effect="GVHD chính không còn thấy đơn này." deadline={form.content.deadline} onDone={setChanged} />
        )}
        {form.status === "Hoàn thành" && (
          <Button kind="primary" to="/thesis">
            Nộp khóa luận
          </Button>
        )}
      </PageHead>
      <div className="mb-5 space-y-3 empty:hidden">
        <FormNotices form={form} late={isEditable(form) && late} done="BCN Khoa đã đồng ý. Bạn nộp khóa luận ở đợt báo cáo 2." />
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
        {open ? (
          <FormSheet form={form} studentExtra={study}>
            <Editor key={form.status} form={form} onChange={setChanged} />
          </FormSheet>
        ) : (
          <FormPaper form={form} />
        )}
        <FormAside form={form} deadline={form.content.deadline} deadlineTitle="Hạn nộp đơn gia hạn" attached={!open} />
      </div>
    </>
  );
}
