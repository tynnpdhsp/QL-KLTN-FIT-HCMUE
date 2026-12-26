import { useState } from "react";
import { useSearchParams } from "react-router";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { Field } from "../components/Field";
import { FormAside } from "../components/forms/FormAside";
import { FormNotices } from "../components/forms/FormNotices";
import { FormSheet, Section } from "../components/forms/FormSheet";
import { type OpenedRecord, RecordDialog } from "../components/forms/RecordDialog";
import { SignSection } from "../components/forms/SignSection";
import { WithdrawButton } from "../components/forms/WithdrawButton";
import { TextArea } from "../components/inputs";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { FormPaper } from "../components/paper/FormPaper";
import { Cell, type Column, Table } from "../components/Table";
import { useLoad } from "../hooks/useLoad";
import { type ChangeForm, type ChangeState, changeErrors, type EarlierChange, earlierOf } from "../model/change";
import { isEditable, subjectOf } from "../model/form";
import { get, post, put } from "../services/api";
import { date } from "../utils/format";

const TITLE = "Phiếu thay đổi đề tài";
const EARLIER: Column<EarlierChange>[] = [
  { title: "Tên đề tài mới", render: (row) => <Cell title={row.new_title} note={`Tên trước đó: ${row.old_title}`} /> },
  { title: "Ngày đồng ý", align: "center", width: "24%", render: (row) => <span className="tabular-nums">{date(row.completed_at)}</span> },
];

interface EditorProps {
  form: ChangeForm;
  onChange: (form: ChangeForm) => void;
}

function Editor({ form, onChange }: EditorProps) {
  const [title, setTitle] = useState(form.content.new_title ?? form.topic.title);
  const [description, setDescription] = useState(form.content.new_description ?? form.topic.description);
  const [checked, setChecked] = useState(false);
  const errors = changeErrors(form, title, description);
  const shown = checked ? errors : {};
  const guides = form.supervisors.map((item) => item.name).join(", ");
  return (
    <>
      <Section title="Nội dung xin thay đổi">
        <div className="space-y-5">
          <Field label="Tên đề tài mới" error={shown.title}>
            <TextArea rows={2} value={title} onChange={setTitle} />
          </Field>
          <Field label="Mô tả đề tài mới" hint="Mẫu 1.1 không in phần mô tả. Các cấp xác nhận xem mô tả trên màn hình." error={shown.description}>
            <TextArea rows={5} value={description} onChange={setDescription} />
          </Field>
          <p className="text-soft">Người hướng dẫn giữ nguyên: {guides}.</p>
        </div>
      </Section>
      <SignSection
        subject={subjectOf(form)}
        action="Gửi phiếu"
        title="Gửi phiếu thay đổi đề tài này?"
        text={`Phiếu được chuyển tới ${form.supervisors[0]?.name}. Đề tài đổi tên sau khi BCN Khoa đồng ý.`}
        done="Đã gửi phiếu thay đổi đề tài."
        valid={!errors.title && !errors.description}
        onCheck={() => setChecked(true)}
        onSave={async () => onChange(await put<ChangeForm>("topic-changes/mine", { title, description }))}
        onSend={async (signature) => {
          onChange(await post<ChangeForm>("topic-changes/mine/submit", { signature }));
          window.scrollTo(0, 0);
        }}
      />
    </>
  );
}

export function TopicChange() {
  const me = useMe();
  const [params, setParams] = useSearchParams();
  const loaded = useLoad(() => get<ChangeState | null>("topic-changes/mine"), []);
  const [changed, setChanged] = useState<ChangeForm>();
  const [renewing, setRenewing] = useState(false);
  const [opened, setOpened] = useState<OpenedRecord>();
  const state = loaded.data;
  const note = me.period ? `Mẫu 1.1, năm học ${me.period.year}` : undefined;

  if (loaded.error || state === undefined) {
    return <PageState title={TITLE} note={note} error={loaded.error} onRetry={loaded.reload} />;
  }
  const latest = renewing ? null : state?.form;
  const form = changed ?? latest ?? state?.blank;
  if (!state || !form) {
    return (
      <>
        <PageHead title={TITLE} note={note} />
        <Panel>
          <div className="flex flex-col items-center gap-4 py-8 text-center">
            <p className="text-balance text-soft">Bạn lập phiếu thay đổi đề tài sau khi phiếu đăng ký được BCN Khoa đồng ý.</p>
            <Button kind="primary" to="/registration">
              Xem phiếu đăng ký
            </Button>
          </div>
        </Panel>
      </>
    );
  }
  const earlier = renewing && state.form ? [earlierOf(state.form), ...state.earlier] : state.earlier;
  const asked = earlier.find((item) => item.id === Number(params.get("form")));
  const shown = opened ?? (asked && { id: asked.id, title: TITLE });
  const open = isEditable(form);
  return (
    <>
      <PageHead title={TITLE} note={note}>
        {form.can_withdraw && (
          <WithdrawButton form={form} what="phiếu" effect="GVHD chính không còn thấy phiếu này." deadline={{ due_at: null }} onDone={setChanged} />
        )}
        {!changed && form.status === "Hoàn thành" && state.blank && <Button onClick={() => setRenewing(true)}>Lập phiếu khác</Button>}
      </PageHead>
      <div className="mb-5 space-y-3 empty:hidden">
        <FormNotices form={form} done={`BCN Khoa đã đồng ý. Đề tài của bạn mang tên mới: ${form.content.new_title}.`} />
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
        {open ? (
          <FormSheet form={form}>
            <Editor key={form.status} form={form} onChange={setChanged} />
          </FormSheet>
        ) : (
          <FormPaper form={form} />
        )}
        <FormAside form={form} attached={!open} />
      </div>
      {earlier.length > 0 && (
        <div className="mt-10">
          <Panel title="Các phiếu trước" flush>
            <Table columns={EARLIER} rows={earlier} empty="" onOpen={(row) => setOpened({ id: row.id, title: TITLE })} />
          </Panel>
        </div>
      )}
      {shown && (
        <RecordDialog
          {...shown}
          onClose={() => {
            setOpened(undefined);
            setParams({}, { replace: true });
          }}
        />
      )}
    </>
  );
}
