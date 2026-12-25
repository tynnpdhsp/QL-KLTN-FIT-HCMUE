import { MIN_PASSWORD } from "../model/account";
import { Field } from "./Field";
import { TextInput } from "./inputs";

export interface Passwords {
  password: string;
  repeat: string;
}

export const NO_PASSWORDS: Passwords = { password: "", repeat: "" };

export function passwordErrors({ password, repeat }: Passwords): Partial<Passwords> {
  return {
    password: [...password].length < MIN_PASSWORD ? `Mật khẩu phải có ít nhất ${MIN_PASSWORD} ký tự.` : undefined,
    repeat: repeat === password ? undefined : "Hai mật khẩu chưa giống nhau.",
  };
}

interface Props {
  values: Passwords;
  onChange: (values: Passwords) => void;
  checked: boolean;
}

export function PasswordFields({ values, onChange, checked }: Props) {
  const errors = checked ? passwordErrors(values) : {};
  return (
    <>
      <Field label="Mật khẩu mới" hint={`Ít nhất ${MIN_PASSWORD} ký tự.`} error={errors.password}>
        <TextInput type="password" autoComplete="new-password" value={values.password} onChange={(password) => onChange({ ...values, password })} />
      </Field>
      <Field label="Nhập lại mật khẩu mới" error={errors.repeat}>
        <TextInput type="password" autoComplete="new-password" value={values.repeat} onChange={(repeat) => onChange({ ...values, repeat })} />
      </Field>
    </>
  );
}
