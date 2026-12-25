import { type FormEvent, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { useSession } from "../app/session";
import { Button } from "../components/Button";
import { toast } from "../components/feedback";
import { NO_PASSWORDS, PasswordFields, passwordErrors } from "../components/PasswordFields";
import { Strip } from "../components/Strip";
import { useLoad } from "../hooks/useLoad";
import { PublicLayout } from "../layout/PublicLayout";
import { post } from "../services/api";

const TITLE = "Đặt mật khẩu";

export function SetPassword() {
  const [query] = useSearchParams();
  const token = query.get("token") ?? "";
  const { logout } = useSession();
  const navigate = useNavigate();
  const owner = useLoad(() => post<{ name: string; email: string }>("auth/link", { token }), [token]);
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
      await post("auth/password", { token, password: values.password });
      await logout();
      toast.ok("Đã đặt mật khẩu. Bạn đăng nhập được ngay.");
      void navigate("/", { replace: true });
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  if (owner.error) {
    return (
      <PublicLayout title={TITLE}>
        <div className="space-y-5">
          <Strip tone="error">{owner.error}</Strip>
          <div className="grid">
            <Button kind="primary" to="/forgot-password">
              Nhận đường dẫn khác
            </Button>
          </div>
        </div>
      </PublicLayout>
    );
  }
  if (!owner.data) {
    return <PublicLayout title={TITLE}>{null}</PublicLayout>;
  }
  return (
    <PublicLayout
      title={TITLE}
      note={
        <>
          Tài khoản của {owner.data.name}, <span className="break-all">{owner.data.email}</span>
        </>
      }
    >
      <form noValidate onSubmit={(event) => void submit(event)} className="space-y-5">
        {failure && <Strip tone="error">{failure}</Strip>}
        <input type="email" autoComplete="username" value={owner.data.email} readOnly hidden />
        <PasswordFields values={values} onChange={setValues} checked={checked} />
        <div className="grid pt-1">
          <Button kind="primary" submit loading={sending}>
            Lưu mật khẩu
          </Button>
        </div>
      </form>
    </PublicLayout>
  );
}
