import { useLoad } from "../../hooks/useLoad";
import { type FormDetail, filePath } from "../../model/form";
import { get } from "../../services/api";
import { Button } from "../Button";
import { FileLink } from "../files";
import { LoadError } from "../LoadError";
import { Modal } from "../Modal";
import { FormPaper } from "../paper/FormPaper";

export interface OpenedRecord {
  id: number;
  title: string;
}

export function RecordDialog({ id, title, onClose }: OpenedRecord & { onClose: () => void }) {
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
