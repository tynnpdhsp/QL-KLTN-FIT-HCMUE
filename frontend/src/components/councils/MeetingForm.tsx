import { type FormEvent, useId, useState } from "react";
import type { CouncilDetail } from "../../model/council";
import { put } from "../../services/api";
import { showFirstError } from "../../utils/errors";
import { nowText } from "../../utils/format";
import { Button } from "../Button";
import { Failure } from "../Failure";
import { toast } from "../feedback";
import { Field } from "../Field";
import { DateTimeInput, TextInput } from "../inputs";
import { Modal } from "../Modal";
import { Strip } from "../Strip";

interface Props {
  council: CouncilDetail;
  onClose: () => void;
  onDone: (council: CouncilDetail) => void;
}

export function MeetingForm({ council, onClose, onDone }: Props) {
  const id = useId();
  const [at, setAt] = useState(council.meets_at);
  const [place, setPlace] = useState(council.place ?? "");
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const isPast = at !== null && at < nowText();
  const left = council.met && !isPast ? council.rows.filter((row) => row.stage === "Chờ hội đồng") : [];

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    setChecked(true);
    if (!at || !place.trim()) {
      showFirstError(form);
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      const saved = await put<CouncilDetail>(`outline-councils/${council.id}/meeting`, { meets_at: at, place });
      toast.ok("Đã lưu lịch họp.");
      onDone(saved);
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title={`Lịch họp của hội đồng ${council.number}`}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" submit form={id} loading={sending}>
            Lưu lịch họp
          </Button>
        </>
      }
    >
      <form id={id} noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
        {failure && <Failure text={failure} />}
        {isPast ? (
          <Strip tone="warn">Thời gian này đã qua. Hệ thống lưu lịch họp mà không gửi email.</Strip>
        ) : (
          <Strip>Hệ thống gửi email cho thành viên hội đồng, SV có đề cương chờ xét và GVHD của SV.</Strip>
        )}
        {left.length > 0 && (
          <Strip tone="warn">
            Hội đồng đã họp nhưng biên bản của {left.map((row) => row.student).join(", ")} chưa hoàn thành. Đặt lịch mới thì biên bản ghi theo
            lịch mới.
          </Strip>
        )}
        <Field label="Thời gian họp" error={checked && !at ? "Hãy nhập thời gian họp." : undefined}>
          <DateTimeInput value={at} onChange={setAt} defaultTime="08:00" />
        </Field>
        <Field label="Địa điểm họp" error={checked && !place.trim() ? "Hãy nhập địa điểm họp." : undefined}>
          <TextInput value={place} onChange={setPlace} maxLength={255} />
        </Field>
      </form>
    </Modal>
  );
}
