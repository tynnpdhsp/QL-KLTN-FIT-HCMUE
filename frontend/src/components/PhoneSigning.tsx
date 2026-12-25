import { LoaderCircle } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { useEffect, useState } from "react";
import { type Signing, signingUrl } from "../model/signing";
import { type ApiError, get, post, remove } from "../services/api";
import { Button } from "./Button";
import { Modal } from "./Modal";
import { Strip } from "./Strip";

const CHECK_EVERY = 2000;

interface Props {
  subject: string;
  onSigned: (image: string) => void;
  onClose: () => void;
}

export function PhoneSigning({ subject, onSigned, onClose }: Props) {
  const [signing, setSigning] = useState<Signing>();
  const [failure, setFailure] = useState<string>();
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let alive = true;
    let opened: Signing | undefined;
    let timer: number | undefined;

    function stop(reason: Error) {
      clearInterval(timer);
      setFailure(reason.message);
    }

    async function check({ code }: Signing) {
      try {
        const { signature } = await get<{ signature: string | null }>(`signings/${code}`);
        if (alive && signature) {
          onSigned(signature);
        }
      } catch (reason) {
        if (alive && (reason as ApiError).status === 409) {
          stop(reason as Error);
        }
      }
    }

    function close() {
      if (opened) {
        void remove(`signings/${opened.code}`).catch(() => undefined);
      }
    }

    async function open() {
      try {
        const fresh = (opened = await post<Signing>("signings", { subject }));
        if (!alive) {
          close();
          return;
        }
        setSigning(fresh);
        timer = window.setInterval(() => void check(fresh), CHECK_EVERY);
      } catch (reason) {
        if (alive) {
          stop(reason as Error);
        }
      }
    }

    setSigning(undefined);
    setFailure(undefined);
    void open();
    return () => {
      alive = false;
      clearInterval(timer);
      close();
    };
  }, [attempt]);

  return (
    <Modal
      title="Ký trên điện thoại"
      onClose={onClose}
      footer={
        failure ? (
          <Button kind="primary" onClick={() => setAttempt(attempt + 1)}>
            Tạo mã khác
          </Button>
        ) : (
          <Button onClick={onClose}>Đóng</Button>
        )
      }
    >
      {failure ? (
        <Strip tone="warn">{failure}</Strip>
      ) : (
        <div className="flex flex-col items-center gap-4 text-center">
          <div className="flex size-60 items-center justify-center">
            {signing ? (
              <QRCodeSVG value={signingUrl(signing)} size={240} level="M" marginSize={2} title="Mã QR để ký trên điện thoại" />
            ) : (
              <LoaderCircle className="size-6 animate-spin text-soft" aria-label="Đang tạo mã" />
            )}
          </div>
          <div>
            <p className="text-balance">Quét mã bằng điện thoại rồi ký. Chữ ký tự hiện vào ô ký trên máy tính.</p>
            {signing && <p className="mt-1 text-[15px] text-soft">Mã dùng được một lần, hết hạn lúc {signing.expires_at.slice(11, 16)}.</p>}
          </div>
        </div>
      )}
    </Modal>
  );
}
