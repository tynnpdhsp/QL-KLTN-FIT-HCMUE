import { ChevronRight } from "lucide-react";
import { type ReactNode, useState } from "react";
import { useLoad } from "../../hooks/useLoad";
import { type FormDetail, filePath } from "../../model/form";
import { type Hearing, hearingsOf, stageOf } from "../../model/outline";
import { get } from "../../services/api";
import { Button } from "../Button";
import { FileLink } from "../files";
import { LoadError } from "../LoadError";
import { Modal } from "../Modal";
import { Panel } from "../Panel";
import { FormPaper } from "../paper/FormPaper";
import { StatusTag, Tag } from "../Tag";

const MINUTES = "Biên bản của hội đồng";

interface Opened {
  id: number;
  title: string;
}

function RecordDialog({ id, title, onClose }: Opened & { onClose: () => void }) {
  const { data: form, error, reload } = useLoad(() => get<FormDetail>(`forms/${id}`), [id]);
  const printed = form?.files.find((file) => file.key === "completed");
  return (
    <Modal
      title={title}
      onClose={onClose}
      wide
      footer={
        <>
          {form && printed && (
            <span className="mr-auto self-center">
              <FileLink href={filePath(form, printed)} name={printed.name} />
            </span>
          )}
          <Button kind="primary" onClick={onClose}>
            Đóng
          </Button>
        </>
      }
    >
      {error && <LoadError message={error} onRetry={reload} />}
      {form && <FormPaper form={form} />}
    </Modal>
  );
}

interface RowProps {
  title: string;
  note?: string;
  tag: ReactNode;
  onOpen?: () => void;
}

function Row({ title, note, tag, onOpen }: RowProps) {
  const text = (
    <>
      <span className="min-w-0 flex-1 text-left">
        <span className="block font-medium">{title}</span>
        {note && <span className="block text-[15px] text-soft">{note}</span>}
      </span>
      {tag}
      <ChevronRight className={`size-5 shrink-0 text-[#9aaaa1] group-hover:text-primary ${onOpen ? "" : "invisible"}`} />
    </>
  );
  return (
    <li>
      {onOpen ? (
        <button type="button" onClick={onOpen} className="group flex w-full items-center gap-3 py-2.5 hover:text-primary">
          {text}
        </button>
      ) : (
        <div className="flex items-center gap-3 py-2.5">{text}</div>
      )}
    </li>
  );
}

function HearingRecords({ hearing, own, onOpen }: { hearing: Hearing; own: number | null; onOpen: (opened: Opened) => void }) {
  const { minutes, reviews, missing, over } = hearing;
  return (
    <ul className="divide-y divide-line-soft">
      {minutes && minutes.id !== own && (
        <Row
          title={MINUTES}
          tag={<StatusTag status={minutes.conclusion && over ? stageOf(minutes.conclusion) : minutes.status} />}
          onOpen={() => onOpen({ id: minutes.id, title: MINUTES })}
        />
      )}
      {reviews
        .filter((review) => review.id !== own)
        .map((review) => (
          <Row
            key={review.id}
            title={review.name}
            note={review.duty}
            tag={<StatusTag status={stageOf(review.conclusion)} />}
            onOpen={() => onOpen({ id: review.id, title: `Phiếu nhận xét của ${review.name}` })}
          />
        ))}
      {!over && missing.map((member) => <Row key={member.name} title={member.name} note={member.duty} tag={<Tag>Chưa ký phiếu</Tag>} />)}
    </ul>
  );
}

export function Records({ form }: { form: FormDetail }) {
  const [opened, setOpened] = useState<Opened>();
  const hearings = hearingsOf(form).filter((item) => item.minutes || item.reviews.length > 0 || item.missing.length > 0);
  if (hearings.length === 0) {
    return null;
  }
  return (
    <Panel title="Nhận xét và biên bản">
      <div className="-my-2.5 space-y-4">
        {hearings.toReversed().map((hearing) => (
          <section key={hearing.number}>
            {hearings.length > 1 && <h3 className="pt-2.5 text-[15px] text-soft">Lần xét {hearing.number}</h3>}
            <HearingRecords hearing={hearing} own={form.id} onOpen={setOpened} />
          </section>
        ))}
      </div>
      {opened && <RecordDialog {...opened} onClose={() => setOpened(undefined)} />}
    </Panel>
  );
}
