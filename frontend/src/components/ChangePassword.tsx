import { type FormEvent, useId, useState } from "react";
import { put } from "../services/api";
import { Button } from "./Button";
import { toast } from "./feedback";
import { Modal } from "./Modal";
import { NO_PASSWORDS, PasswordFields, passwordErrors } from "./PasswordFields";
import { Strip } from "./Strip";

export function ChangePassword({ onClose }: { onClose: () => void }) {
  const id = useId();
  const [values, setValues] = useState(NO_PASSWORDS);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    const errors = passwordErrors(values);
    if (errors.password || errors.repeat) {
      return;
    }
    setSending(true);
    try {
      await put("auth/password", { password: values.password });
      toast.ok("Đã đổi mật khẩu.");
      onClose();
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title="Đổi mật khẩu"
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" submit form={id} loading={sending}>
            Đổi mật khẩu
          </Button>
        </>
      }
    >
      <form id={id} noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
        {failure && <Strip tone="error">{failure}</Strip>}
        <PasswordFields values={values} onChange={setValues} checked={checked} />
      </form>
    </Modal>
  );
}
