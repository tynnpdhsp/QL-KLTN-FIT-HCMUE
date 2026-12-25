import { type FormEvent, useState } from "react";
import { Link } from "react-router";
import { Button } from "../components/Button";
import { Field } from "../components/Field";
import { TextInput } from "../components/inputs";
import { Strip } from "../components/Strip";
import { PublicLayout } from "../layout/PublicLayout";
import { emailError } from "../model/account";
import { post } from "../services/api";

export function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [state, setState] = useState<"typing" | "sending" | "sent">("typing");
  const error = emailError(email);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (error) {
      return;
    }
    setState("sending");
    setFailure(undefined);
    try {
      await post("auth/forgot", { email });
      setState("sent");
    } catch (reason) {
      setFailure((reason as Error).message);
      setState("typing");
    }
  }

  return (
    <PublicLayout title="Quên mật khẩu" note="Nhập email để nhận đường dẫn đặt mật khẩu.">
      {state === "sent" ? (
        <Strip tone="ok">
          Nếu {email.trim()} là email của một tài khoản, bạn sẽ nhận được đường dẫn trong vài phút. Hãy xem cả mục thư rác.
        </Strip>
      ) : (
        <form noValidate onSubmit={(event) => void submit(event)} className="space-y-5">
          {failure && <Strip tone="error">{failure}</Strip>}
          <Field label="Email" error={checked ? error : undefined}>
            <TextInput type="email" autoComplete="username" autoFocus value={email} onChange={setEmail} />
          </Field>
          <div className="grid pt-1">
            <Button kind="primary" submit loading={state === "sending"}>
              Gửi đường dẫn
            </Button>
          </div>
        </form>
      )}
      <p className="mt-5 text-center">
        <Link to="/" className="text-link hover:underline">
          Về trang đăng nhập
        </Link>
      </p>
    </PublicLayout>
  );
}
