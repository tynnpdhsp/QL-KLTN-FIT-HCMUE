import { Plus, X } from "lucide-react";
import { type FormEvent, useId, useRef, useState } from "react";
import { useLoad } from "../../hooks/useLoad";
import { CHAIR, type CouncilDetail, MEMBER, SECRETARY, type Seat } from "../../model/council";
import type { Lecturer } from "../../model/form";
import { get, post, put } from "../../services/api";
import { showFirstError } from "../../utils/errors";
import { Button } from "../Button";
import { Failure } from "../Failure";
import { toast } from "../feedback";
import { Field } from "../Field";
import { type Option, Select } from "../inputs";
import { LoadError } from "../LoadError";
import { Modal } from "../Modal";

interface Slot {
  id: number;
  duty: string;
  lecturer: number | null;
}

interface Props {
  council?: CouncilDetail;
  onClose: () => void;
  onDone: (council: CouncilDetail) => void;
}

function slotsOf(members: Seat[] | undefined): Slot[] {
  return members
    ? members.map(({ duty, lecturer_id }, id) => ({ id, duty, lecturer: lecturer_id }))
    : [CHAIR, SECRETARY, MEMBER].map((duty, id) => ({ id, duty, lecturer: null }));
}

function optionsOf(lecturers: Lecturer[], members: Seat[]): Option<number>[] {
  const known = new Set(lecturers.map((item) => item.id));
  return [
    ...lecturers.map((item) => ({ value: item.id, label: `${item.name}, ${item.department?.name ?? item.workplace ?? "ngoài trường"}` })),
    ...members.filter((item) => !known.has(item.lecturer_id)).map((item) => ({ value: item.lecturer_id, label: item.name })),
  ];
}

export function CouncilForm({ council, onClose, onDone }: Props) {
  const id = useId();
  const lecturers = useLoad(() => get<Lecturer[]>("lecturers"), []);
  const [slots, setSlots] = useState(() => slotsOf(council?.members));
  const count = useRef(slots.length);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const options = optionsOf(lecturers.data ?? [], council?.members ?? []);
  const members = slots.filter((slot) => slot.duty === MEMBER);

  const set = (slot: Slot, lecturer: number | null) => setSlots(slots.map((item) => (item.id === slot.id ? { ...item, lecturer } : item)));
  const free = (slot: Slot) => options.filter(({ value }) => value === slot.lecturer || slots.every((item) => item.lecturer !== value));

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    setChecked(true);
    if (slots.some((slot) => slot.lecturer === null)) {
      showFirstError(form);
      return;
    }
    setSending(true);
    setFailure(undefined);
    const body = { members: slots.map(({ lecturer, duty }) => ({ lecturer_id: lecturer, duty })) };
    try {
      const saved = council
        ? await put<CouncilDetail>(`outline-councils/${council.id}/members`, body)
        : await post<CouncilDetail>("outline-councils", body);
      toast.ok(council ? "Đã lưu thành viên hội đồng." : `Đã lập hội đồng ${saved.number}.`);
      onDone(saved);
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  function field(slot: Slot, label: string) {
    return (
      <Field key={slot.id} label={label} error={checked && slot.lecturer === null ? `Hãy chọn ${label}.` : undefined}>
        <div className="flex gap-2">
          <Select options={free(slot)} value={slot.lecturer} onChange={(value) => set(slot, value)} placeholder="Chọn GV" />
          {slot.duty === MEMBER && members.length > 1 && (
            <Button
              kind="text"
              icon={<X />}
              aria-label={`Bỏ ${label}`}
              title={`Bỏ ${label}`}
              onClick={() => setSlots(slots.filter((item) => item.id !== slot.id))}
            />
          )}
        </div>
      </Field>
    );
  }

  return (
    <Modal
      title={council ? `Sửa thành viên hội đồng ${council.number}` : "Lập hội đồng thông qua đề cương"}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" submit form={id} loading={sending} disabled={!lecturers.data}>
            {council ? "Lưu thành viên" : "Lập hội đồng"}
          </Button>
        </>
      }
    >
      {lecturers.error ? (
        <LoadError message={lecturers.error} onRetry={lecturers.reload} />
      ) : (
        <form id={id} noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
          {failure && <Failure text={failure} />}
          {slots.filter((slot) => slot.duty !== MEMBER).map((slot) => field(slot, slot.duty))}
          {members.map((slot, index) => field(slot, members.length > 1 ? `${MEMBER} ${index + 1}` : MEMBER))}
          <Button icon={<Plus />} onClick={() => setSlots([...slots, { id: count.current++, duty: MEMBER, lecturer: null }])}>
            Thêm Ủy viên
          </Button>
        </form>
      )}
    </Modal>
  );
}
