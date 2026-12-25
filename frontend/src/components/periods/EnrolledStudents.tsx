import { FileUp, Plus, UserMinus } from "lucide-react";
import { useState } from "react";
import { useLoad } from "../../hooks/useLoad";
import type { Account, EnrolledStudent } from "../../model/account";
import type { Period } from "../../model/period";
import { get, post, remove } from "../../services/api";
import { matches } from "../../utils/search";
import { RosterUpload } from "../accounts/RosterUpload";
import { Button } from "../Button";
import { FactStrip } from "../FactStrip";
import { confirm, toast } from "../feedback";
import { LoadError } from "../LoadError";
import { Modal } from "../Modal";
import { Panel } from "../Panel";
import { SearchBox } from "../SearchBox";
import { Cell, type Column, Table } from "../Table";
import { StatusTag } from "../Tag";

const NOT_REGISTERED = "Chưa đăng ký";
const CANDIDATES = 20;

const COLUMNS: Column<EnrolledStudent>[] = [
  { title: "SV", render: (row) => <Cell title={row.name} note={row.code} /> },
  { title: "Ngành", width: "24%", render: (row) => row.major },
  { title: "Lớp", width: "18%", render: (row) => row.class_name },
  { title: "Phiếu đăng ký", align: "center", width: "20%", render: (row) => <StatusTag status={row.registration ?? NOT_REGISTERED} /> },
];

interface DetailProps {
  period: Period;
  student: EnrolledStudent;
  onClose: () => void;
  onDone: () => void;
}

function StudentDetail({ period, student, onClose, onDone }: DetailProps) {
  const [sending, setSending] = useState(false);
  const kept = period.ended_on ? "Đợt khóa luận đã kết thúc." : student.registered && "SV đã gửi phiếu đăng ký nên không gỡ được.";

  async function dismiss() {
    const agreed = await confirm({
      title: `Gỡ ${student.name} khỏi đợt?`,
      text: "SV không đăng ký được đề tài trong đợt này nữa. Tài khoản của SV vẫn còn.",
      action: "Gỡ khỏi đợt",
      danger: true,
    });
    if (!agreed) {
      return;
    }
    setSending(true);
    try {
      await remove(`periods/${period.id}/students/${student.id}`);
      toast.ok("Đã gỡ SV khỏi đợt.");
      onDone();
      onClose();
    } catch (reason) {
      toast.error((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title={student.name}
      onClose={onClose}
      footer={
        <>
          {kept ? (
            <p className="mr-auto self-center text-soft">{kept}</p>
          ) : (
            <Button icon={<UserMinus />} loading={sending} onClick={() => void dismiss()}>
              Gỡ khỏi đợt
            </Button>
          )}
          <Button kind="primary" onClick={onClose}>
            Đóng
          </Button>
        </>
      }
    >
      <FactStrip
        items={[
          { label: "Mã số SV", value: student.code },
          { label: "Lớp", value: student.class_name },
          { label: "Ngành", value: student.major },
          { label: "Phiếu đăng ký", value: <StatusTag status={student.registration ?? NOT_REGISTERED} /> },
          { label: "Email", value: student.email, wide: true },
        ]}
      />
    </Modal>
  );
}

interface AddProps {
  period: Period;
  enrolled: EnrolledStudent[];
  onClose: () => void;
  onDone: () => void;
}

function AddStudents({ period, enrolled, onClose, onDone }: AddProps) {
  const users = useLoad(() => get<Account[]>("users"), []);
  const [query, setQuery] = useState("");
  const [adding, setAdding] = useState<number>();
  const inside = new Set(enrolled.map((item) => item.id));
  const found = (users.data ?? []).filter((item) => item.student && !inside.has(item.id) && matches(`${item.name} ${item.email} ${item.student.code}`, query));

  async function add(account: Account) {
    setAdding(account.id);
    try {
      await post(`periods/${period.id}/students`, { student_id: account.id });
      toast.ok(`Đã thêm ${account.name} vào đợt.`);
      onDone();
    } catch (reason) {
      toast.error((reason as Error).message);
    } finally {
      setAdding(undefined);
    }
  }

  const columns: Column<Account>[] = [
    { title: "SV", render: (row) => <Cell title={row.name} note={`${row.student?.code}, ${row.student?.major.name}`} /> },
    {
      title: "Thêm vào đợt",
      align: "center",
      width: "28%",
      render: (row) => (
        <Button loading={adding === row.id} aria-label={`Thêm ${row.name}`} onClick={() => void add(row)}>
          Thêm
        </Button>
      ),
    },
  ];

  return (
    <Modal
      title="Thêm SV vào đợt"
      onClose={onClose}
      footer={
        <Button kind="primary" onClick={onClose}>
          Xong
        </Button>
      }
    >
      <SearchBox label="Tìm tên, email hoặc mã số SV" value={query} onChange={setQuery} />
      <div className="mt-4">
        {users.error ? (
          <LoadError message={users.error} onRetry={users.reload} />
        ) : (
          <Table columns={columns} rows={found.slice(0, CANDIDATES)} loading={users.loading} empty="Không còn tài khoản SV nào phù hợp ngoài đợt" />
        )}
        {found.length > CANDIDATES && <p className="mt-3 text-soft">Còn {found.length - CANDIDATES} SV khác. Hãy gõ tên hoặc mã số để tìm.</p>}
      </div>
    </Modal>
  );
}

interface Props {
  period: Period;
  students: EnrolledStudent[] | undefined;
  loading: boolean;
  onDone: () => void;
}

export function EnrolledStudents({ period, students = [], loading, onDone }: Props) {
  const [query, setQuery] = useState("");
  const [opened, setOpened] = useState<EnrolledStudent>();
  const [dialog, setDialog] = useState<"add" | "upload">();
  const rows = students.filter((item) => matches(`${item.name} ${item.code}`, query));

  return (
    <>
      <Panel
        extra={
          <div className="flex w-full flex-wrap items-center gap-3 pb-3">
            <div className="w-full sm:mr-auto sm:w-80">
              <SearchBox label="Tìm tên hoặc mã số SV" value={query} onChange={setQuery} />
            </div>
            {!period.ended_on && (
              <>
                <Button icon={<FileUp />} onClick={() => setDialog("upload")}>
                  Tải lên danh sách
                </Button>
                <Button kind="primary" icon={<Plus />} onClick={() => setDialog("add")}>
                  Thêm SV
                </Button>
              </>
            )}
          </div>
        }
        flush
      >
        <Table
          columns={COLUMNS}
          rows={rows}
          loading={loading}
          empty={students.length === 0 ? "Đợt này chưa có SV nào" : "Không tìm thấy SV phù hợp"}
          onOpen={setOpened}
        />
      </Panel>
      {opened && <StudentDetail period={period} student={opened} onClose={() => setOpened(undefined)} onDone={onDone} />}
      {dialog === "add" && <AddStudents period={period} enrolled={students} onClose={() => setDialog(undefined)} onDone={onDone} />}
      {dialog === "upload" && (
        <RosterUpload
          title="Tải lên danh sách SV của đợt"
          action="Thêm vào đợt"
          path={`periods/${period.id}/students/import`}
          kind="student"
          hint="SV phải có tài khoản từ trước. Hệ thống chỉ đọc cột Mã số SV."
          done={(added) => (added > 0 ? `Đã thêm ${added} SV vào đợt.` : "Không có SV nào được thêm.")}
          onClose={() => setDialog(undefined)}
          onDone={onDone}
        />
      )}
    </>
  );
}
