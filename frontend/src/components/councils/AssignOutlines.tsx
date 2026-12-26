import { useState } from "react";
import { useLoad } from "../../hooks/useLoad";
import type { CouncilDetail, OutlineRow } from "../../model/council";
import { get } from "../../services/api";
import { matches } from "../../utils/search";
import { Button } from "../Button";
import { LoadError } from "../LoadError";
import { Modal } from "../Modal";
import { SearchBox } from "../SearchBox";
import { Cell, type Column, Table } from "../Table";
import { useAssign } from "./useAssign";

interface Props {
  council: CouncilDetail;
  onClose: () => void;
  onDone: (council: CouncilDetail) => void;
}

export function AssignOutlines({ council, onClose, onDone }: Props) {
  const outlines = useLoad(() => get<OutlineRow[]>("outlines"), []);
  const [query, setQuery] = useState("");
  const [chosen, setChosen] = useState<number[]>([]);
  const { assign, sending } = useAssign(onDone);
  const free = (outlines.data ?? []).filter((row) => row.assignable);
  const rows = free.filter((row) => matches(`${row.student} ${row.code} ${row.major} ${row.topic}`, query));
  const whole = rows.length > 0 && rows.every((row) => chosen.includes(row.id));

  function toggle(ids: number[], on: boolean) {
    setChosen(on ? [...new Set([...chosen, ...ids])] : chosen.filter((id) => !ids.includes(id)));
  }

  const columns: Column<OutlineRow>[] = [
    {
      title: "SV",
      render: (row) => (
        <label className="flex cursor-pointer items-start gap-3">
          <input
            type="checkbox"
            className="mt-1 size-4 shrink-0 accent-primary"
            checked={chosen.includes(row.id)}
            onChange={(event) => toggle([row.id], event.target.checked)}
          />
          <Cell title={row.student} note={row.topic} />
        </label>
      ),
    },
    { title: "Ngành", width: "32%", render: (row) => row.major },
  ];

  return (
    <Modal
      title={`Gán đề cương cho hội đồng ${council.number}`}
      onClose={onClose}
      wide
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" loading={sending} disabled={chosen.length === 0} onClick={() => void assign(council, chosen)}>
            {chosen.length > 0 ? `Gán ${chosen.length} đề cương` : "Gán đề cương"}
          </Button>
        </>
      }
    >
      {outlines.error ? (
        <LoadError message={outlines.error} onRetry={outlines.reload} />
      ) : (
        <>
          {free.length > 0 && (
            <div className="mb-3 flex flex-wrap items-center gap-x-6 gap-y-3">
              <div className="w-full sm:w-96">
                <SearchBox label="Tìm tên, mã số SV, ngành hoặc đề tài" value={query} onChange={setQuery} />
              </div>
              <label className="flex cursor-pointer items-center gap-2.5">
                <input
                  type="checkbox"
                  className="size-4 accent-primary"
                  checked={whole}
                  onChange={(event) =>
                    toggle(
                      rows.map((row) => row.id),
                      event.target.checked,
                    )
                  }
                />
                Chọn cả {rows.length} đề cương
              </label>
            </div>
          )}
          <Table
            key={query}
            size={10}
            columns={columns}
            rows={rows}
            loading={outlines.loading}
            empty={free.length > 0 ? "Không tìm thấy đề cương phù hợp" : "Mọi đề cương BCN Khoa đã đồng ý đều có hội đồng"}
          />
        </>
      )}
    </Modal>
  );
}
