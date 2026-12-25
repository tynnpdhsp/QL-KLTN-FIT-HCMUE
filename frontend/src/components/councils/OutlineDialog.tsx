import { Undo2 } from "lucide-react";
import { useState } from "react";
import { useLoad } from "../../hooks/useLoad";
import { type Council, type CouncilDetail, councilLabel, type OutlineRow } from "../../model/council";
import { type OutlineForm, sourceLabel } from "../../model/outline";
import { get, remove } from "../../services/api";
import { dateTime } from "../../utils/format";
import { Button } from "../Button";
import { FactStrip } from "../FactStrip";
import { confirm, toast } from "../feedback";
import { Field } from "../Field";
import { FileLink } from "../files";
import { Records } from "../forms/Records";
import { Select } from "../inputs";
import { Modal } from "../Modal";
import { StatusTag } from "../Tag";
import { useAssign } from "./useAssign";

interface Props {
  row: OutlineRow;
  councils: Council[];
  onClose: () => void;
  onDone: () => void;
}

function meetingOf({ meets_at, place }: OutlineRow): string {
  return meets_at ? `${dateTime(meets_at)}, ${place}` : "";
}

function reasonOf({ council, stage, meets_at }: OutlineRow): string {
  if (council === null) {
    return "BCN Khoa đồng ý thì mới gán được cho hội đồng.";
  }
  return meets_at && stage === "Chờ hội đồng" ? "Hội đồng đã họp nên không gỡ được đề cương." : "Hội đồng đã có kết luận về đề cương này.";
}

export function OutlineDialog({ row, councils, onClose, onDone }: Props) {
  const { data: form } = useLoad(() => get<OutlineForm>(`forms/${row.id}`), [row.id]);
  const [chosen, setChosen] = useState<number | null>(null);
  const [releasing, setReleasing] = useState(false);
  const finish = (_: CouncilDetail | void) => {
    onDone();
    onClose();
  };
  const { assign, sending } = useAssign(finish);
  const council = councils.find((item) => item.id === chosen);

  async function release() {
    const agreed = await confirm({
      title: `Gỡ đề cương khỏi hội đồng ${row.council}?`,
      text: `Thành viên hội đồng không còn thấy đề cương của ${row.student}. Bạn gán được đề cương này cho hội đồng khác.`,
      action: "Gỡ đề cương",
      danger: true,
    });
    if (!agreed) {
      return;
    }
    setReleasing(true);
    try {
      await remove(`outline-councils/${row.council_id}/outlines/${row.id}`);
      toast.ok("Đã gỡ đề cương khỏi hội đồng.");
      finish();
    } catch (reason) {
      toast.error((reason as Error).message);
      setReleasing(false);
    }
  }

  return (
    <Modal
      title={row.student}
      onClose={onClose}
      footer={
        <>
          {row.releasable && (
            <Button icon={<Undo2 />} loading={releasing} onClick={() => void release()}>
              Gỡ khỏi hội đồng
            </Button>
          )}
          {row.assignable && (
            <Button kind="primary" loading={sending} disabled={!council} onClick={() => council && void assign(council, [row.id])}>
              Gán đề cương
            </Button>
          )}
          {!row.releasable && !row.assignable && <p className="mr-auto self-center text-soft">{reasonOf(row)}</p>}
          {!row.assignable && (
            <Button kind="primary" onClick={onClose}>
              Đóng
            </Button>
          )}
        </>
      }
    >
      <div className="space-y-5">
        <FactStrip
          items={[
            { label: "Đề tài", value: <span className="font-medium">{row.topic}</span>, wide: true },
            { label: "Mã số SV", value: row.code },
            { label: "Ngành", value: row.major },
            { label: row.guides.length > 1 ? "Hai GVHD" : "GVHD", value: row.guides.join("; ") },
            { label: "Trạng thái", value: <StatusTag status={row.stage} /> },
            { label: "Hội đồng", value: row.council && `Hội đồng ${row.council}` },
            { label: row.hearing > 1 ? `Lịch họp lần ${row.hearing}` : "Lịch họp", value: meetingOf(row) },
            {
              label: "Tệp",
              value: (
                <span className="flex flex-wrap gap-x-5 gap-y-1">
                  {row.files.map((file) => (
                    <FileLink key={file.key} href={`forms/${row.id}/files/${file.key}`} name={sourceLabel(file.key)} />
                  ))}
                </span>
              ),
              wide: true,
            },
          ]}
        />
        {form && <Records form={form} />}
        {row.assignable && (
          <Field label="Hội đồng xét đề cương" hint={councils.length === 0 ? "Chưa có hội đồng nào. Hãy lập hội đồng trước." : undefined}>
            <Select
              options={councils.map((item) => ({ value: item.id, label: councilLabel(item) }))}
              value={chosen}
              onChange={setChosen}
              placeholder="Chọn hội đồng"
            />
          </Field>
        )}
      </div>
    </Modal>
  );
}
