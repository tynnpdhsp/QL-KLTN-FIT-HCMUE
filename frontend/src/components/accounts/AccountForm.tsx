import { type FormEvent, useId, useState } from "react";
import { useMe } from "../../app/session";
import { useLoad } from "../../hooks/useLoad";
import { type Account, type Category, DEGREES, emailError, needed, ROLES, TITLES } from "../../model/account";
import type { RoleName } from "../../model/user";
import { get, post, put } from "../../services/api";
import { showFirstError } from "../../utils/errors";
import { Button } from "../Button";
import { Checks } from "../Checks";
import { Failure } from "../Failure";
import { toast } from "../feedback";
import { Field } from "../Field";
import { Select, TextInput } from "../inputs";
import { Modal } from "../Modal";

interface Draft {
  name: string;
  email: string;
  roles: RoleName[];
  code: string;
  major_id: number | null;
  course: string;
  class_name: string;
  program: string;
  title: string | null;
  degree: string | null;
  workplace: string;
  department_id: number | null;
}

type Errors = Partial<Record<keyof Draft, string>>;

function draftOf(account?: Account): Draft {
  const { student, lecturer } = account ?? {};
  return {
    name: account?.name ?? "",
    email: account?.email ?? "",
    roles: account?.roles ?? [],
    code: student?.code ?? "",
    major_id: student?.major.id ?? null,
    course: student?.course ?? "",
    class_name: student?.class_name ?? "",
    program: student?.program ?? "Chính quy",
    title: lecturer?.title ?? null,
    degree: lecturer?.degree ?? null,
    workplace: lecturer?.workplace ?? "",
    department_id: lecturer?.department?.id ?? null,
  };
}

function errorsOf(draft: Draft, studying: boolean): Errors {
  const errors: Errors = { name: needed(draft.name, "họ và tên"), email: emailError(draft.email) };
  if (draft.roles.length === 0) {
    errors.roles = "Hãy chọn ít nhất một vai trò.";
  }
  if (draft.roles.includes("Bộ môn") && draft.department_id === null) {
    errors.department_id = "Vai trò Bộ môn cần có bộ môn.";
  }
  if (studying) {
    errors.code = needed(draft.code, "mã số SV");
    errors.major_id = draft.major_id === null ? "Hãy chọn ngành." : undefined;
    errors.course = needed(draft.course, "khóa");
    errors.class_name = needed(draft.class_name, "lớp");
    errors.program = needed(draft.program, "hệ đào tạo");
  }
  return errors;
}

function bodyOf(draft: Draft): object {
  const { name, email, roles, code, major_id, course, class_name, program, title, degree, workplace, department_id } = draft;
  return {
    name,
    email,
    roles,
    student: { code, major_id, course, class_name, program },
    lecturer: { title, degree, workplace, department_id },
  };
}

function options(items: Category[] | undefined) {
  return (items ?? []).map((item) => ({ value: item.id, label: item.name }));
}

function savedText(email: string, account?: Account): string {
  const address = email.trim().toLowerCase();
  if (!account) {
    return `Đã tạo tài khoản và gửi email tới ${address}.`;
  }
  return account.activated || account.email === address ? "Đã lưu tài khoản." : `Đã lưu tài khoản và gửi lại email tới ${address}.`;
}

const same = (values: string[]) => values.map((value) => ({ value, label: value }));

interface PartProps {
  draft: Draft;
  errors: Errors;
  onChange: (changes: Partial<Draft>) => void;
}

function StudyFields({ draft, errors, onChange }: PartProps) {
  const majors = useLoad(() => get<Category[]>("majors"), []);
  return (
    <div className="grid gap-5 border-t border-line-soft pt-5 sm:grid-cols-2">
      <Field label="Mã số SV" error={errors.code}>
        <TextInput value={draft.code} onChange={(code) => onChange({ code })} />
      </Field>
      <Field label="Ngành" error={majors.error ?? errors.major_id}>
        <Select options={options(majors.data)} value={draft.major_id} onChange={(major_id) => onChange({ major_id })} placeholder="Chọn ngành" />
      </Field>
      <Field label="Khóa" error={errors.course}>
        <TextInput value={draft.course} onChange={(course) => onChange({ course })} />
      </Field>
      <Field label="Lớp" error={errors.class_name}>
        <TextInput value={draft.class_name} onChange={(class_name) => onChange({ class_name })} />
      </Field>
      <Field label="Hệ đào tạo" error={errors.program}>
        <TextInput value={draft.program} onChange={(program) => onChange({ program })} />
      </Field>
    </div>
  );
}

function WorkFields({ draft, errors, onChange }: PartProps) {
  const departments = useLoad(() => get<Category[]>("departments"), []);
  return (
    <div className="grid gap-5 border-t border-line-soft pt-5 sm:grid-cols-2">
      <div className="sm:col-span-2">
        <Field label="Bộ môn" hint="GV ngoài trường thì để trống." error={departments.error ?? errors.department_id}>
          <Select options={options(departments.data)} value={draft.department_id} onChange={(department_id) => onChange({ department_id })} placeholder="Không có" />
        </Field>
      </div>
      <Field label="Học hàm">
        <Select options={same(TITLES)} value={draft.title} onChange={(title) => onChange({ title })} placeholder="Không có" />
      </Field>
      <Field label="Học vị">
        <Select options={same(DEGREES)} value={draft.degree} onChange={(degree) => onChange({ degree })} placeholder="Không có" />
      </Field>
      <div className="sm:col-span-2">
        <Field label="Đơn vị công tác">
          <TextInput value={draft.workplace} onChange={(workplace) => onChange({ workplace })} />
        </Field>
      </div>
    </div>
  );
}

function toggled(roles: RoleName[], role: RoleName): RoleName[] {
  const next = roles.includes(role) ? roles.filter((item) => item !== role) : [...roles, role];
  return next.includes("GV") ? next : next.filter((item) => item !== "Bộ môn");
}

interface FormProps {
  account?: Account;
  onClose: () => void;
  onDone: () => void;
}

export function AccountForm({ account, onClose, onDone }: FormProps) {
  const me = useMe();
  const id = useId();
  const [draft, setDraft] = useState(() => draftOf(account));
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const studying = Boolean(account?.student) || draft.roles.includes("SV");
  const teaching = Boolean(account?.lecturer) || draft.roles.includes("GV");
  const errors = errorsOf(draft, studying);
  const shown = checked ? errors : {};
  const change = (changes: Partial<Draft>) => setDraft({ ...draft, ...changes });
  const closed: Partial<Record<RoleName, boolean>> = {
    SV: teaching,
    GV: studying,
    "Bộ môn": !draft.roles.includes("GV"),
    "Quản trị": account?.id === me.id,
  };

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setChecked(true);
    if (Object.values(errors).some(Boolean)) {
      showFirstError(event.currentTarget);
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      await (account ? put(`users/${account.id}`, bodyOf(draft)) : post("users", bodyOf(draft)));
      toast.ok(savedText(draft.email, account));
      onDone();
      onClose();
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title={account ? "Sửa tài khoản" : "Tạo tài khoản"}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" submit form={id} loading={sending}>
            {account ? "Lưu" : "Tạo tài khoản"}
          </Button>
        </>
      }
    >
      <form id={id} noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
        {failure && <Failure text={failure} />}
        <div className="grid gap-5 sm:grid-cols-2">
          <Field label="Họ và tên" error={shown.name}>
            <TextInput value={draft.name} onChange={(name) => change({ name })} />
          </Field>
          <Field label="Email" error={shown.email}>
            <TextInput type="email" value={draft.email} onChange={(email) => change({ email })} />
          </Field>
        </div>
        <Field label="Vai trò" error={shown.roles}>
          <Checks
            label="Vai trò"
            items={ROLES.map((value) => ({ value, disabled: closed[value] }))}
            values={draft.roles}
            onToggle={(role) => change({ roles: toggled(draft.roles, role) })}
          />
        </Field>
        {studying && <StudyFields draft={draft} errors={shown} onChange={change} />}
        {teaching && <WorkFields draft={draft} errors={shown} onChange={change} />}
      </form>
    </Modal>
  );
}
