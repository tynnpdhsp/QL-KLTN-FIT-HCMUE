import { UserPlus, X } from "lucide-react";
import { useState } from "react";
import { type Lecturer, type Opinion, rankOf } from "../../model/form";
import { Button } from "../Button";
import { Field } from "../Field";
import { InviteDialog } from "./InviteDialog";

interface Props {
  opinion: Opinion;
  onChange: (part: Partial<Opinion>) => void;
}

function Chosen({ invited }: { invited: Lecturer | null }) {
  if (!invited) {
    return <p className="text-hint">Không mời</p>;
  }
  return (
    <>
      <p className="truncate">{invited.name}</p>
      <p className="truncate text-sm text-soft">{rankOf(invited)}</p>
    </>
  );
}

export function GuidingFields({ opinion: { capable, invited }, onChange }: Props) {
  const [choosing, setChoosing] = useState(false);
  return (
    <>
      <Field label="Người hướng dẫn thứ hai" hint={invited ? "Phiếu tới GV này trước Bộ môn." : undefined}>
        <div className="flex min-h-[54px] items-center gap-3 rounded-control border border-line py-1.5 pr-1.5 pl-3">
          <UserPlus className="size-5 shrink-0 text-soft" />
          <div className="min-w-0 flex-1">
            <Chosen invited={invited} />
          </div>
          {invited && <Button kind="text" icon={<X />} aria-label="Bỏ mời" title="Bỏ mời" onClick={() => onChange({ invited: null })} />}
          <Button onClick={() => setChoosing(true)}>{invited ? "Đổi" : "Chọn GV"}</Button>
        </div>
      </Field>
      <label className="flex cursor-pointer items-start gap-2.5">
        <input
          type="checkbox"
          className="mt-1 size-4 shrink-0 accent-primary"
          checked={capable}
          onChange={(event) => onChange({ capable: event.target.checked })}
        />
        <span className="text-balance">
          Xác nhận SV đủ năng lực làm khóa luận
          <span className="mt-0.5 block text-[15px] text-soft">Dùng khi SV chưa đủ điều kiện làm khóa luận.</span>
        </span>
      </label>
      {choosing && (
        <InviteDialog
          onClose={() => setChoosing(false)}
          onChoose={(lecturer) => {
            onChange({ invited: lecturer });
            setChoosing(false);
          }}
        />
      )}
    </>
  );
}
