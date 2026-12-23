import { type FormEvent, useState } from "react";
import { useNavigate } from "react-router";
import { useSession } from "../app/session";
import { Button } from "../components/Button";
import { Field } from "../components/Field";
import { TextInput } from "../components/inputs";
import { Strip } from "../components/Strip";

const STAGES = ["Đăng ký đề tài", "Đề cương", "Khóa luận", "Bảo vệ"];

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
    <main className="grid min-h-dvh lg:grid-cols-[1fr_1.1fr]">
      <section className="hidden flex-col justify-between bg-primary-dark p-12 text-white lg:flex xl:p-16">
        <div className="flex items-center gap-4">
          <span className="rounded-item bg-white p-2.5">
            <img src="/logo.png" alt="" className="h-12" />
          </span>
          <p className="leading-relaxed">
            <span className="block font-semibold">Khoa Công nghệ Thông tin</span>
            Trường Đại học Sư phạm Thành phố Hồ Chí Minh
          </p>
        </div>
        <div>
          <p className="max-w-xl text-4xl leading-tight font-semibold">{"Quản lý khóa\u00a0luận tốt\u00a0nghiệp"}</p>
          <p className="mt-4 max-w-lg text-lg leading-relaxed text-white/85">
            Đăng ký đề tài, nộp đề cương, nộp khóa luận và bảo vệ trên cùng một hệ thống.
          </p>
        </div>
        <ol className="grid grid-cols-[1.5fr_1fr_1fr_1fr] border-t border-white/25 text-white/85">
          {STAGES.map((stage, index) => (
            <li key={stage} className="pt-4 pr-3">
              <span className="block text-2xl font-semibold text-white">{index + 1}</span>
              <span className="mt-1 block">{stage}</span>
            </li>
          ))}
        </ol>
      </section>
      <section className="flex flex-col items-center justify-center px-4 py-10">
        <div className="w-full max-w-[420px]">
          <img src="/logo.png" alt="Logo Khoa Công nghệ Thông tin" className="mx-auto h-20 lg:hidden" />
          <h1 className="mt-5 text-center text-[26px] font-semibold text-balance lg:mt-0 lg:text-left">
            <span className="lg:hidden">{"Quản lý khóa\u00a0luận tốt\u00a0nghiệp"}</span>
            <span className="hidden lg:inline">Đăng nhập</span>
          </h1>
          <p className="mt-2 text-center text-balance text-soft lg:text-left">
            <span className="lg:hidden">Khoa Công nghệ Thông tin, Trường Đại học Sư phạm Thành phố Hồ Chí Minh</span>
            <span className="hidden lg:inline">Dùng email và mật khẩu khoa đã cấp.</span>
          </p>
          <form noValidate onSubmit={(event) => void submit(event)} className="mt-7 space-y-5 rounded-panel bg-white p-6 shadow-panel sm:p-8">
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
