import { type FormEvent, useState } from "react";
import { useNavigate } from "react-router";
import { useSession } from "../app/session";
import { Brand } from "../components/Brand";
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
    <main className="grid min-h-dvh lg:grid-cols-[1.62fr_1fr]">
      <section className="photo-tall hidden flex-col justify-end p-14 lg:flex">
        <p className="text-[44px] leading-[1.18] font-bold tracking-[-0.02em]">
          Hệ thống quản lý
          <br />
          khóa luận tốt nghiệp
        </p>
      </section>
      <section className="flex flex-col items-center px-5 py-9">
        <div className="w-full max-w-[400px]">
          <Brand school="block" />
        </div>
        <div className="my-auto w-full max-w-[400px] py-10">
          <h1 className="text-3xl leading-tight font-bold tracking-[-0.01em]">Đăng nhập</h1>
          <p className="mt-2 text-soft">Dùng email và mật khẩu khoa đã cấp.</p>
          <form noValidate onSubmit={(event) => void submit(event)} className="mt-6 space-y-5">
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
        </div>
      </section>
    </main>
  );
}
