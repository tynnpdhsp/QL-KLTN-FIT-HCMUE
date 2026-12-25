import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { confirm, toast } from "../components/feedback";
import { Field } from "../components/Field";
import { FileInput, FileLink } from "../components/files";
import { FormAside } from "../components/forms/FormAside";
import { FormNotices } from "../components/forms/FormNotices";
import { FormSheet, Section } from "../components/forms/FormSheet";
import { WithdrawButton } from "../components/forms/WithdrawButton";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { FormPaper } from "../components/paper/FormPaper";
import { SignaturePad } from "../components/SignaturePad";
import { Strip } from "../components/Strip";
import { useLoad } from "../hooks/useLoad";
import { filePath, isEditable, type RegistrationForm, subjectOf } from "../model/form";
import { get, post, put, upload } from "../services/api";

interface Opened {
  form: RegistrationForm | null;
  wanted?: number;
  notice?: string;
  failure?: string;
}

async function open(topicId: number | null): Promise<Opened> {
  const form = await get<RegistrationForm | null>("registrations/mine");
  if (!topicId || form?.topic.id === topicId) {
    return { form };
  }
  if (form) {
    const wanted = form.content.deadline.locked ? undefined : topicId;
    return isEditable(form) ? { form, wanted } : { form, notice: "Bạn đã có phiếu đăng ký trong đợt này." };
  }
  try {
    return { form: await post<RegistrationForm>("registrations", { topic_id: topicId }) };
  } catch (reason) {
    return { form, failure: (reason as Error).message };
  }
}

interface SendProps {
  form: RegistrationForm;
  onChange: (form: RegistrationForm) => void;
}

function SendSection({ form, onChange }: SendProps) {
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string>();
  const [signature, setSignature] = useState<string | null>(null);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const transcript = form.files.find((item) => item.key === "transcript");
  const missing = checked && !transcript ? "Hãy tải lên bảng điểm trước khi gửi." : undefined;

  async function attach(chosen: File | null) {
    if (!chosen) {
      return;
    }
    setFile(chosen);
    setFileError(undefined);
    try {
      onChange(await upload<RegistrationForm>("registrations/mine/transcript", { file: chosen }, "PUT"));
      toast.ok("Đã lưu bảng điểm.");
    } catch (reason) {
      setFileError((reason as Error).message);
    } finally {
      setFile(null);
    }
  }

  async function send() {
    setChecked(true);
    if (!transcript || !signature) {
      return;
    }
    const lecturer = form.supervisors[0]?.name;
    const text = `Phiếu được chuyển tới ${lecturer}. Bạn rút phiếu về để sửa được khi GVHD chính chưa cho ý kiến.`;
    if (!(await confirm({ title: "Gửi phiếu đăng ký này?", text, action: "Gửi phiếu" }))) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      onChange(await post<RegistrationForm>("registrations/mine/submit", { signature }));
      toast.ok("Đã gửi phiếu đăng ký.");
      window.scrollTo(0, 0);
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Section title="Bảng điểm và chữ ký">
      <div className="space-y-5">
        {failure && <Strip tone="error">{failure}</Strip>}
        <Field label="Bảng điểm" hint="Tệp .pdf, .jpg hoặc .png." error={fileError ?? missing}>
          <FileInput
            accept=".pdf,.jpg,.jpeg,.png"
            file={file}
            onChange={(chosen) => void attach(chosen)}
            current={transcript && <FileLink href={filePath(form, transcript)} name={transcript.name} />}
          />
        </Field>
        <Field label="Chữ ký của bạn" error={checked && !signature ? "Hãy ký trước khi gửi." : undefined}>
          <SignaturePad subject={subjectOf(form)} onChange={setSignature} />
        </Field>
        <div className="flex justify-end">
          <Button kind="primary" loading={sending} disabled={Boolean(file)} onClick={() => void send()}>
            Gửi phiếu
          </Button>
        </div>
      </div>
    </Section>
  );
}

function Sheet({ form, onChange }: SendProps) {
  const { deadline } = form.content;
  const open = isEditable(form) && !deadline.locked;
  return (
    <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
      {open ? (
        <FormSheet form={form} topicExtra={<Button to="/topics">Đổi đề tài</Button>}>
          <SendSection key={form.status} form={form} onChange={onChange} />
        </FormSheet>
      ) : (
        <FormPaper form={form} />
      )}
      <FormAside form={form} deadline={deadline} deadlineTitle="Hạn đăng ký" attached={!open} />
    </div>
  );
}

export function Registration() {
  const me = useMe();
  const [params, setParams] = useSearchParams();
  const opening = useRef<Promise<Opened>>(null);
  const loaded = useLoad(() => (opening.current ??= open(Number(params.get("topic")) || null)), []);
  const [changed, setChanged] = useState<RegistrationForm>();
  const [refusal, setRefusal] = useState<string>();
  const form = changed ?? loaded.data?.form;
  const failure = refusal ?? loaded.data?.failure;
  const notice = changed ? undefined : loaded.data?.notice;

  async function change(topicId: number, current: RegistrationForm) {
    const agreed = await confirm({
      title: "Đổi sang đề tài này?",
      text: `Phiếu của bạn đang ghi đề tài “${current.topic.title}”.`,
      action: "Đổi đề tài",
    });
    if (!agreed) {
      return;
    }
    try {
      setChanged(await put<RegistrationForm>("registrations/mine", { topic_id: topicId }));
      toast.ok("Đã đổi đề tài.");
    } catch (reason) {
      setRefusal((reason as Error).message);
    }
  }

  useEffect(() => {
    const opened = loaded.data;
    if (opened && params.has("topic")) {
      setParams({}, { replace: true });
    }
    if (opened?.form && opened.wanted) {
      void change(opened.wanted, opened.form);
    }
  }, [loaded.data]);

  function reload() {
    opening.current = null;
    loaded.reload();
  }

  const note = me.period ? `Mẫu 1, năm học ${me.period.year}` : undefined;

  if (loaded.error || form === undefined) {
    return <PageState title="Phiếu đăng ký đề tài" note={note} error={loaded.error} onRetry={reload} />;
  }
  return (
    <>
      <PageHead title="Phiếu đăng ký đề tài" note={note}>
        {form?.can_withdraw && (
          <WithdrawButton
            form={form}
            what="phiếu"
            effect="GVHD chính không còn thấy phiếu này. Trong lúc bạn sửa, SV khác đăng ký được đề tài này."
            deadline={form.content.deadline}
            onDone={setChanged}
          />
        )}
      </PageHead>
      <div className="mb-5 space-y-3 empty:hidden">
        {failure && <Strip tone="error">{failure}</Strip>}
        {notice && <Strip>{notice}</Strip>}
        {form && (
          <FormNotices
            form={form}
            late={isEditable(form) && form.content.deadline.locked && "Đã qua hạn đăng ký đề tài."}
            done="Phiếu đăng ký đã được BCN Khoa đồng ý."
          />
        )}
      </div>
      {form ? (
        <Sheet form={form} onChange={setChanged} />
      ) : (
        <Panel>
          <div className="flex flex-col items-center gap-4 py-8 text-center">
            <p className="text-soft">Bạn chưa đăng ký đề tài.</p>
            <Button kind="primary" to="/topics">
              Xem danh sách đề tài
            </Button>
          </div>
        </Panel>
      )}
    </>
  );
}
