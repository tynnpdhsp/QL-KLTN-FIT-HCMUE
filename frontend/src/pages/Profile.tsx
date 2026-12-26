import { type FormEvent, useState } from "react";
import { Button } from "../components/Button";
import { FactRows } from "../components/FactRows";
import { Failure } from "../components/Failure";
import { toast } from "../components/feedback";
import { Field } from "../components/Field";
import { DateTimeInput, Select, TextInput } from "../components/inputs";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { useLoad } from "../hooks/useLoad";
import { DEGREES, emailError, type Profile as ProfileData, TITLES } from "../model/account";
import { get, put } from "../services/api";
import { showFirstError } from "../utils/errors";

const TITLE = "Thông tin cá nhân";
const same = (values: string[]) => values.map((value) => ({ value, label: value }));

interface Draft {
  email: string;
  phone: string;
  address: string;
  birthday: string | null;
  birthplace: string;
  title: string | null;
  degree: string | null;
  workplace: string;
}

function draftOf(profile: ProfileData): Draft {
  return {
    email: profile.email,
    phone: profile.phone ?? "",
    address: profile.address ?? "",
    birthday: profile.birthday,
    birthplace: profile.birthplace ?? "",
    title: profile.lecturer?.title ?? null,
    degree: profile.lecturer?.degree ?? null,
    workplace: profile.lecturer?.workplace ?? "",
  };
}

function factsOf({ name, student, lecturer }: ProfileData) {
  return [
    { label: "Họ và tên", value: name },
    ...(student
      ? [
          { label: "Mã số SV", value: student.code },
          { label: "Ngành", value: student.major.name },
          { label: "Khóa", value: student.course },
          { label: "Lớp", value: student.class_name },
          { label: "Hệ đào tạo", value: student.program },
        ]
      : []),
    ...(lecturer ? [{ label: "Bộ môn", value: lecturer.department?.name }] : []),
  ];
}

function ProfileForm({ profile, onDone }: { profile: ProfileData; onDone: () => void }) {
  const [draft, setDraft] = useState(() => draftOf(profile));
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const [wrongDay, setWrongDay] = useState(false);
  const change = (changes: Partial<Draft>) => setDraft({ ...draft, ...changes });
  const error = emailError(draft.email);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setChecked(true);
    if (error || wrongDay) {
      showFirstError(event.currentTarget);
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      await put("profile", draft);
      toast.ok("Đã lưu thông tin cá nhân.");
      onDone();
    } catch (reason) {
      setFailure((reason as Error).message);
    } finally {
      setSending(false);
    }
  }

  return (
    <form noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
      {failure && <Failure text={failure} />}
      <div className="grid gap-5 sm:grid-cols-2">
        {profile.student && (
          <>
            <Field label="Ngày sinh" error={checked && wrongDay ? "Ngày sinh không hợp lệ." : undefined}>
              <DateTimeInput
                dateOnly
                value={draft.birthday}
                onChange={(birthday, text) => {
                  change({ birthday });
                  setWrongDay(!birthday && text !== "");
                }}
              />
            </Field>
            <Field label="Nơi sinh">
              <TextInput value={draft.birthplace} onChange={(birthplace) => change({ birthplace })} />
            </Field>
          </>
        )}
        {profile.lecturer && (
          <>
            <Field label="Học hàm">
              <Select options={same(TITLES)} value={draft.title} onChange={(title) => change({ title })} placeholder="Không có" />
            </Field>
            <Field label="Học vị">
              <Select options={same(DEGREES)} value={draft.degree} onChange={(degree) => change({ degree })} placeholder="Không có" />
            </Field>
            <div className="sm:col-span-2">
              <Field label="Đơn vị công tác">
                <TextInput value={draft.workplace} onChange={(workplace) => change({ workplace })} />
              </Field>
            </div>
          </>
        )}
        <Field label="Điện thoại">
          <TextInput type="tel" autoComplete="tel" value={draft.phone} onChange={(phone) => change({ phone })} />
        </Field>
        <Field label="Email" hint="Cũng là email đăng nhập." error={checked ? error : undefined}>
          <TextInput type="email" autoComplete="email" value={draft.email} onChange={(email) => change({ email })} />
        </Field>
        <div className="sm:col-span-2">
          <Field label="Địa chỉ liên lạc">
            <TextInput autoComplete="street-address" value={draft.address} onChange={(address) => change({ address })} />
          </Field>
        </div>
      </div>
      <div className="flex justify-end">
        <Button kind="primary" submit loading={sending}>
          Lưu
        </Button>
      </div>
    </form>
  );
}

export function Profile() {
  const { data: profile, error, reload } = useLoad(() => get<ProfileData>("profile"), []);
  if (error || !profile) {
    return <PageState title={TITLE} error={error} onRetry={reload} />;
  }
  return (
    <>
      <PageHead title={TITLE} note="Các biểu mẫu lập sau khi lưu dùng thông tin mới. Biểu mẫu đã hoàn thành không đổi." />
      <div className="grid items-start gap-x-14 gap-y-9 lg:grid-cols-[3fr_2fr]">
        <Panel title="Thông tin bạn tự cập nhật">
          <ProfileForm profile={profile} onDone={reload} />
        </Panel>
        <Panel title="Thông tin khoa quản lý" flush>
          <FactRows items={factsOf(profile)} />
          <p className="mt-3 text-soft">Thông tin này chưa đúng thì bạn báo Quản trị sửa.</p>
        </Panel>
      </div>
    </>
  );
}
