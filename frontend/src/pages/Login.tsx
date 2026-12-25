import { type FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router";
import { useSession } from "../app/session";
import { Button } from "../components/Button";
import { Field } from "../components/Field";
import { TextInput } from "../components/inputs";
import { Strip } from "../components/Strip";
import { PublicLayout } from "../layout/PublicLayout";

export function Login() {
  const { login } = useSession();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string>();
  const [sending, setSending] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!email.trim() || !password) {
      setError("Hãy nhập email và mật khẩu.");
      return;
    }
    setSending(true);
    try {
      await login(email, password);
      void navigate("/", { replace: true });
    } catch (reason) {
      setError((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <PublicLayout title="Đăng nhập" note="Dùng tài khoản khoa đã cấp.">
      <form noValidate onSubmit={(event) => void submit(event)} className="space-y-5">
        {error && <Strip tone="error">{error}</Strip>}
        <Field label="Email">
          <TextInput type="email" autoComplete="username" autoFocus value={email} onChange={setEmail} />
        </Field>
        <Field label="Mật khẩu">
          <TextInput type="password" autoComplete="current-password" value={password} onChange={setPassword} />
        </Field>
        <div className="grid pt-1">
          <Button kind="primary" submit loading={sending}>
            Đăng nhập
          </Button>
        </div>
        <p className="text-center">
          <Link to="/forgot-password" className="text-link hover:underline">
            Quên mật khẩu
          </Link>
        </p>
      </form>
    </PublicLayout>
  );
}
