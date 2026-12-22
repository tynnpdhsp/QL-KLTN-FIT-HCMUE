import { type FormEvent, useState } from "react";
import { useNavigate } from "react-router";
import { useSession } from "../app/session";
import { Button } from "../components/Button";
import { Field } from "../components/Field";
import { TextInput } from "../components/inputs";
import { Strip } from "../components/Strip";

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
    <main className="flex min-h-dvh flex-col items-center justify-center px-4 py-10">
      <img src="/logo.png" alt="Logo Khoa Công nghệ Thông tin" className="h-20" />
      <h1 className="mt-5 text-center text-2xl font-semibold">Quản lý khóa luận tốt nghiệp</h1>
      <p className="mt-2 text-center text-soft">
        Khoa Công nghệ Thông tin
        <br />
        Trường Đại học Sư phạm Thành phố Hồ Chí Minh
      </p>
      <form
        noValidate
        onSubmit={(event) => void submit(event)}
        className="mt-7 w-full max-w-[420px] space-y-5 rounded-panel bg-white p-6 shadow-panel sm:p-8"
      >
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
      </form>
    </main>
  );
}
