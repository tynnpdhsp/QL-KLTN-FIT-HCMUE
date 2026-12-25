import { useState } from "react";
import { Button } from "../components/Button";
import { Field } from "../components/Field";
import { SignaturePad } from "../components/SignaturePad";
import { Strip } from "../components/Strip";
import { useLoad } from "../hooks/useLoad";
import { PublicLayout } from "../layout/PublicLayout";
import type { Signer } from "../model/signing";
import { type ApiError, get, put } from "../services/api";

const TITLE = "Ký tên";

function Message({ tone, title, text }: { tone: "ok" | "error"; title: string; text: string }) {
  return (
    <PublicLayout title={TITLE}>
      <Strip tone={tone}>{title}</Strip>
      <p className="mt-4 text-soft">{text}</p>
    </PublicLayout>
  );
}

export function PhoneSign({ code }: { code: string }) {
  const signer = useLoad(() => get<Signer>(`signings/${code}/signer`), [code]);
  const [signature, setSignature] = useState<string | null>(null);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<ApiError>();
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);
  const gone = signer.error ?? (failure?.status === 409 ? failure.message : undefined);

  async function send() {
    setChecked(true);
    if (!signature) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      await put(`signings/${code}/signature`, { signature });
      setSent(true);
    } catch (reason) {
      setFailure(reason as ApiError);
      setSending(false);
    }
  }

  if (gone) {
    return <Message tone="error" title={gone} text="Bạn mở lại mã trên máy tính rồi quét lại." />;
  }
  if (sent) {
    return <Message tone="ok" title="Đã gửi chữ ký về máy tính." text="Bạn đóng trang này rồi làm tiếp trên máy tính." />;
  }
  if (!signer.data) {
    return <PublicLayout title={TITLE}>{null}</PublicLayout>;
  }
  return (
    <PublicLayout
      title={TITLE}
      note={
        <>
          Người ký: <b className="font-semibold text-ink">{signer.data.name}</b>
          {signer.data.subject && <span className="mt-1 block">{signer.data.subject}</span>}
        </>
      }
    >
      <div className="space-y-5">
        {failure && <Strip tone="error">{failure.message}</Strip>}
        <Field label="Chữ ký của bạn" error={checked && !signature ? "Hãy ký trước khi gửi." : undefined}>
          <SignaturePad height={240} onChange={setSignature} />
        </Field>
        <div className="grid">
          <Button kind="primary" loading={sending} onClick={() => void send()}>
            Gửi chữ ký
          </Button>
        </div>
      </div>
    </PublicLayout>
  );
}
