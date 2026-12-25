import { FileUp, Lock, LockOpen, Pencil, Plus } from "lucide-react";
import { useState } from "react";
import { useMe } from "../app/session";
import { AccountForm } from "../components/accounts/AccountForm";
import { RosterUpload } from "../components/accounts/RosterUpload";
import { Button } from "../components/Button";
import { FactStrip } from "../components/FactStrip";
import { confirm, toast } from "../components/feedback";
import { Select } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { SearchBox } from "../components/SearchBox";
import { Segmented } from "../components/Segmented";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { type Account, accountStatus, ROLES, type RosterKind } from "../model/account";
import type { RoleName } from "../model/user";
import { get, put } from "../services/api";
import { matches } from "../utils/search";

const PAGE_SIZE = 50;

const COLUMNS: Column<Account>[] = [
  {
    title: "Họ và tên",
    width: "34%",
    render: (row) => <Cell title={row.name} note={<span className="break-all">{row.email}</span>} />,
  },
  { title: "Vai trò", render: (row) => <span className="text-right sm:text-left">{row.roles.join(", ")}</span> },
  {
    title: "Ngành, bộ môn",
    width: "28%",
    render: (row) => <span className="text-right sm:text-left">{row.student?.major.name ?? row.lecturer?.department?.name ?? "–"}</span>,
  },
  { title: "Trạng thái", align: "center", width: "17%", render: (row) => <StatusTag status={accountStatus(row)} /> },
];

function factsOf(account: Account) {
  const { email, phone, roles, student, lecturer } = account;
  return [
    { label: "Email", value: email },
    { label: "Điện thoại", value: phone },
    { label: "Vai trò", value: roles.join(", ") },
    { label: "Trạng thái", value: <StatusTag status={accountStatus(account)} /> },
    ...(student
      ? [
          { label: "Mã số SV", value: student.code },
          { label: "Ngành", value: student.major.name },
          { label: "Khóa", value: student.course },
          { label: "Lớp", value: student.class_name },
          { label: "Hệ đào tạo", value: student.program },
        ]
      : []),
    ...(lecturer
      ? [
          { label: "Bộ môn", value: lecturer.department?.name, wide: true },
          { label: "Học hàm", value: lecturer.title },
          { label: "Học vị", value: lecturer.degree },
          { label: "Đơn vị công tác", value: lecturer.workplace, wide: true },
        ]
      : []),
  ];
}

interface DetailProps {
  account: Account;
  onClose: () => void;
  onEdit: () => void;
  onDone: () => void;
}

function AccountDetail({ account, onClose, onEdit, onDone }: DetailProps) {
  const me = useMe();
  const [sending, setSending] = useState(false);
  const { locked } = account;

  async function turn() {
    const agreed = await confirm({
      title: locked ? "Mở khóa tài khoản này?" : "Khóa tài khoản này?",
      text: locked ? `${account.name} đăng nhập lại được.` : `${account.name} không đăng nhập được nữa.`,
      action: locked ? "Mở khóa" : "Khóa tài khoản",
      danger: !locked,
    });
    if (!agreed) {
      return;
    }
    setSending(true);
    try {
      await put(`users/${account.id}/lock`, { locked: !locked });
      toast.ok(locked ? "Đã mở khóa tài khoản." : "Đã khóa tài khoản.");
      onDone();
      onClose();
    } catch (reason) {
      toast.error((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title={account.name}
      onClose={onClose}
      footer={
        <>
          {account.id !== me.id && (
            <Button icon={locked ? <LockOpen /> : <Lock />} loading={sending} onClick={() => void turn()}>
              {locked ? "Mở khóa" : "Khóa"}
            </Button>
          )}
          <Button kind="primary" icon={<Pencil />} disabled={sending} onClick={onEdit}>
            Sửa
          </Button>
        </>
      }
    >
      <FactStrip items={factsOf(account)} />
    </Modal>
  );
}

function AccountUpload({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const [kind, setKind] = useState<RosterKind>("student");
  return (
    <RosterUpload
      title="Tải lên danh sách tài khoản"
      action="Tạo tài khoản"
      path={`users/import?kind=${kind}`}
      kind={kind}
      hint="Mỗi người trong danh sách nhận một email để đặt mật khẩu."
      done={(added) => (added > 0 ? `Đã tạo ${added} tài khoản và gửi email đặt mật khẩu.` : "Không có tài khoản nào được tạo.")}
      onClose={onClose}
      onDone={onDone}
    >
      <Segmented
        label="Loại danh sách"
        items={[
          { value: "student", label: "Danh sách SV" },
          { value: "lecturer", label: "Danh sách GV" },
        ]}
        value={kind}
        onChange={setKind}
      />
    </RosterUpload>
  );
}

export function Users() {
  const users = useLoad(() => get<Account[]>("users"), []);
  const [query, setQuery] = useState("");
  const [role, setRole] = useState<RoleName | null>(null);
  const [shown, setShown] = useState(PAGE_SIZE);
  const [opened, setOpened] = useState<Account>();
  const [form, setForm] = useState<{ account?: Account }>();
  const [uploading, setUploading] = useState(false);
  const rows = (users.data ?? []).filter(
    (item) => (!role || item.roles.includes(role)) && matches(`${item.name} ${item.email} ${item.student?.code ?? ""}`, query),
  );

  return (
    <>
      <PageHead title="Tài khoản">
        <Button icon={<FileUp />} onClick={() => setUploading(true)}>
          Tải lên danh sách
        </Button>
        <Button kind="primary" icon={<Plus />} onClick={() => setForm({})}>
          Tạo tài khoản
        </Button>
      </PageHead>
      <Panel
        extra={
          <div className="flex w-full flex-wrap items-center gap-3 pb-3">
            <h2 className="mr-auto text-lg font-semibold">{users.data ? `${rows.length} tài khoản` : "Tài khoản"}</h2>
            <div className="w-full sm:w-80">
              <SearchBox label="Tìm tên, email hoặc mã số SV" value={query} onChange={setQuery} />
            </div>
            <div className="w-full sm:w-48">
              <Select label="Vai trò" options={ROLES.map((value) => ({ value, label: value }))} value={role} onChange={setRole} placeholder="Mọi vai trò" />
            </div>
          </div>
        }
        flush
      >
        {users.error ? (
          <LoadError message={users.error} onRetry={users.reload} />
        ) : (
          <>
            <Table columns={COLUMNS} rows={rows.slice(0, shown)} loading={users.loading} empty="Không tìm thấy tài khoản phù hợp" onOpen={setOpened} />
            {rows.length > shown && (
              <div className="mt-5 text-center">
                <Button onClick={() => setShown(shown + PAGE_SIZE)}>Xem thêm {Math.min(PAGE_SIZE, rows.length - shown)} tài khoản</Button>
              </div>
            )}
          </>
        )}
      </Panel>
      {opened && (
        <AccountDetail
          account={opened}
          onClose={() => setOpened(undefined)}
          onEdit={() => {
            setForm({ account: opened });
            setOpened(undefined);
          }}
          onDone={users.reload}
        />
      )}
      {form && <AccountForm account={form.account} onClose={() => setForm(undefined)} onDone={users.reload} />}
      {uploading && <AccountUpload onClose={() => setUploading(false)} onDone={users.reload} />}
    </>
  );
}
