import { useState } from "react";
import { useMe } from "../../app/session";
import { useLoad } from "../../hooks/useLoad";
import { type Lecturer, rankOf } from "../../model/form";
import { get } from "../../services/api";
import { matches } from "../../utils/search";
import { LoadError } from "../LoadError";
import { Modal } from "../Modal";
import { SearchBox } from "../SearchBox";
import { Cell, type Column, Table } from "../Table";

const SHOWN = 20;

const COLUMNS: Column<Lecturer>[] = [
  { title: "GV", render: (row) => <Cell title={row.name} note={rankOf(row)} /> },
  {
    title: "Đơn vị",
    width: "52%",
    render: (row) => <span className="text-right sm:text-left">{row.department ? `Bộ môn ${row.department.name}` : (row.workplace ?? "–")}</span>,
  },
];

interface Props {
  onChoose: (lecturer: Lecturer) => void;
  onClose: () => void;
}

export function InviteDialog({ onChoose, onClose }: Props) {
  const me = useMe();
  const lecturers = useLoad(() => get<Lecturer[]>("lecturers"), []);
  const [query, setQuery] = useState("");
  const found = (lecturers.data ?? []).filter(
    (item) => item.id !== me.id && matches(`${item.name} ${item.email} ${item.department?.name ?? ""} ${item.workplace ?? ""}`, query),
  );

  return (
    <Modal
      title="Mời người hướng dẫn thứ hai"
      onClose={onClose}
      footer={<p className="mr-auto text-pretty text-soft">GV ngoài trường chưa có tài khoản thì bạn báo Quản trị tạo trước rồi mời.</p>}
    >
      <SearchBox label="Tìm tên, email hoặc đơn vị" value={query} onChange={setQuery} />
      <div className="mt-4">
        {lecturers.error ? (
          <LoadError message={lecturers.error} onRetry={lecturers.reload} />
        ) : (
          <Table columns={COLUMNS} rows={found.slice(0, SHOWN)} loading={lecturers.loading} empty="Không tìm thấy GV phù hợp" onOpen={onChoose} />
        )}
      </div>
      {found.length > SHOWN && <p className="mt-3 text-soft">Còn {found.length - SHOWN} GV khác. Hãy gõ tên để tìm.</p>}
    </Modal>
  );
}
