import { Plus } from "lucide-react";
import { useState } from "react";
import { Button } from "../components/Button";
import { Checks } from "../components/Checks";
import { Choices } from "../components/Choices";
import { Field } from "../components/Field";
import { FactStrip } from "../components/FactStrip";
import { confirm, toast } from "../components/feedback";
import { FileInput, FileLink } from "../components/files";
import { DateTimeInput, NumberInput, Select, TextArea, TextInput } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { SearchBox } from "../components/SearchBox";
import { Tabs } from "../components/Tabs";
import { SignaturePad } from "../components/SignaturePad";
import { Steps } from "../components/Steps";
import { Strip } from "../components/Strip";
import { Cell, type Column, Table } from "../components/Table";
import { StatusTag } from "../components/Tag";

interface Row {
  id: number;
  title: string;
  note: string;
  status: string;
  score: string;
}

const ROWS: Row[] = [
  { id: 1, title: "Xây dựng hệ thống gợi ý tài liệu học tập cho sinh viên", note: "Trần Quốc Bảo", status: "Chờ duyệt", score: "8,5" },
  { id: 2, title: "Nhận dạng chữ viết tay tiếng Việt", note: "Bùi Đức Trí", status: "Đã duyệt", score: "9,0" },
  { id: 3, title: "Trí tuệ nhân tạo trong giáo dục", note: "Đặng Ngọc Lan", status: "Không duyệt", score: "–" },
];
const COLUMNS: Column<Row>[] = [
  { title: "Đề tài", render: (row) => <Cell title={row.title} note={row.note} /> },
  { title: "Trạng thái", align: "center", width: "20%", render: (row) => <StatusTag status={row.status} /> },
  { title: "Điểm", align: "center", width: "15%", render: (row) => <span className="tabular-nums">{row.score}</span> },
];
const STATUSES = ["Nháp", "Chờ Bộ môn", "Không đồng ý", "Hoàn thành", "Chưa quét", "Đạt", "Chưa đạt", "Đã khóa", "Chưa đặt hạn"];
const FILTERS = [
  { value: "all", label: "Tất cả", count: 3 },
  { value: "waiting", label: "Chờ duyệt", count: 1 },
  { value: "approved", label: "Đã duyệt", count: 1 },
];

export default function Showcase() {
  const [filter, setFilter] = useState("all");
  const [opened, setOpened] = useState<Row>();
  const [text, setText] = useState("");
  const [amount, setAmount] = useState<number | null>(20);
  const [department, setDepartment] = useState<number | null>(null);
  const [due, setDue] = useState<string | null>("2027-01-20T23:59");
  const [roles, setRoles] = useState(["GV"]);
  const [file, setFile] = useState<File | null>(null);
  const [signature, setSignature] = useState<string | null>(null);

  async function ask() {
    const agreed = await confirm({ title: "Gỡ đề tài này?", text: "SV không còn thấy đề tài trong danh sách.", action: "Gỡ đề tài", danger: true });
    if (agreed) {
      toast.ok("Đã gỡ đề tài.");
    }
  }

  return (
    <>
      <PageHead title="Thành phần dùng chung" note="Trang này chỉ có khi chạy ở máy phát triển">
        <Button onClick={() => void ask()}>Hỏi lại</Button>
        <Button kind="primary" icon={<Plus />} onClick={() => toast.ok("Đã lưu.")}>
          Thêm đề tài
        </Button>
      </PageHead>
      <div className="space-y-5">
        <Panel title="Năm học 2026 – 2027" extra={<Tabs label="Trạng thái" items={FILTERS} value={filter} onChange={setFilter} />} flush>
          <Table size={2} columns={COLUMNS} rows={ROWS} empty="Chưa có đề tài" onOpen={setOpened} footer={["Tổng", "", "17,5"]} />
        </Panel>
        <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
          <Panel title="Ô nhập">
            <div className="grid gap-5 sm:grid-cols-2">
              <Field label="Tên đề tài" error={text ? undefined : "Hãy nhập tên đề tài."}>
                <TextInput value={text} onChange={setText} />
              </Field>
              <Field label="Bộ môn phụ trách">
                <Select
                  options={[
                    { value: 1, label: "Khoa học Máy tính" },
                    { value: 2, label: "Công nghệ Giáo dục" },
                  ]}
                  value={department}
                  onChange={setDepartment}
                  placeholder="Chọn bộ môn"
                />
              </Field>
              <Field label="Dung lượng tệp tối đa (MB)" hint="Từ 1 đến 100 MB.">
                <NumberInput value={amount} onChange={setAmount} />
              </Field>
              <Field label="Hạn nộp">
                <DateTimeInput value={due} onChange={setDue} />
              </Field>
              <div className="sm:col-span-2">
                <Field label="Mô tả">
                  <TextArea value={text} onChange={setText} />
                </Field>
              </div>
              <Field label="Kết luận">
                <Choices
                  label="Kết luận"
                  options={[
                    { value: 1, label: "Thông qua đề cương" },
                    { value: 2, label: "Không thông qua đề cương" },
                  ]}
                  value={department}
                  onChange={setDepartment}
                />
              </Field>
              <Field label="Vai trò">
                <Checks
                  label="Vai trò"
                  items={[{ value: "GV" }, { value: "Bộ môn" }, { value: "SV", disabled: true }]}
                  values={roles}
                  onToggle={(role) => setRoles(roles.includes(role) ? roles.filter((item) => item !== role) : [...roles, role])}
                />
              </Field>
              <Field label="Tìm kiếm">
                <SearchBox label="Tìm tên đề tài" value={text} onChange={setText} />
              </Field>
              <div className="sm:col-span-2">
                <Field label="Tệp .pdf" hint="Tối đa 20 MB.">
                  <FileInput accept=".pdf" file={file} onChange={setFile} />
                </Field>
              </div>
              <div className="sm:col-span-2">
                <Field label="Chữ ký" hint={signature ? "Đã ký." : undefined}>
                  <SignaturePad subject="Trang mẫu" onChange={setSignature} />
                </Field>
              </div>
            </div>
          </Panel>
          <div className="space-y-5">
            <Panel title="Các cấp xác nhận">
              <Steps
                steps={[
                  { name: "GVHD chính", state: "agreed", person: "Trần Quốc Bảo", comment: "Đồng ý hướng dẫn.", note: null, at: "2026-12-20T10:12", signature: null },
                  { name: "Bộ môn", state: "waiting", person: null, comment: null, note: null, at: null, signature: null },
                  { name: "BCN Khoa", state: "next", person: null, comment: null, note: null, at: null, signature: null },
                ]}
              />
            </Panel>
            <Panel title="Trạng thái">
              <div className="flex flex-wrap gap-2">
                {STATUSES.map((status) => (
                  <StatusTag key={status} status={status} />
                ))}
              </div>
            </Panel>
          </div>
        </div>
        <Strip>Bạn đã có phiếu đăng ký trong đợt này.</Strip>
        <Strip tone="ok">Khóa luận đã được nộp.</Strip>
        <Strip tone="warn">Đã qua hạn nộp khóa luận.</Strip>
        <Strip tone="error">Bộ môn không đồng ý: tên đề tài còn rộng.</Strip>
        <Panel flush>
          <LoadError message="Không kết nối được tới máy chủ." onRetry={() => toast.error("Vẫn chưa kết nối được.")} />
        </Panel>
      </div>
      {opened && (
        <Modal
          title={opened.title}
          onClose={() => setOpened(undefined)}
          footer={
            <>
              <Button onClick={() => setOpened(undefined)}>Đóng</Button>
              <Button kind="primary">Sửa</Button>
            </>
          }
        >
          <FactStrip
            items={[
              { label: "GV ra đề tài", value: opened.note },
              { label: "Trạng thái", value: <StatusTag status={opened.status} /> },
              { label: "Tệp", value: <FileLink href="theses/1/files/pdf" name="Khoa_luan_49.01.104.901.pdf" />, wide: true },
            ]}
          />
        </Modal>
      )}
    </>
  );
}
