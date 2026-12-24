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
    <main className="grid min-h-dvh lg:grid-cols-[1.62fr_1fr]">
      <section className="photo-tall hidden flex-col justify-end p-14 lg:flex">
        <p className="font-serif text-5xl leading-[1.12] font-semibold">
          Quản lý
          <br />
          khóa luận tốt nghiệp
        </p>
        <p className="mt-3.5 text-lg">Đăng ký đề tài, nộp đề cương, nộp khóa luận và bảo vệ.</p>
      </section>
      <section className="flex flex-col items-center justify-center px-5 py-10">
        <div className="w-full max-w-[380px]">
          <img src="/logo.png" alt="Logo Khoa Công nghệ Thông tin" className="h-18" />
          <p className="mt-4 leading-relaxed">
            <strong className="block font-semibold">Khoa Công nghệ Thông tin</strong>
            <span className="text-soft">Trường Đại học Sư phạm Thành phố Hồ Chí Minh</span>
          </p>
          <h1 className="mt-9 font-serif text-[33px] leading-tight font-semibold">Đăng nhập</h1>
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
