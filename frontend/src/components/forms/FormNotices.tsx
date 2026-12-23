import type { FormDetail } from "../../model/form";
import { Strip } from "../Strip";

interface Props {
  form: FormDetail;
  late?: string | false;
  done?: string;
}

export function FormNotices({ form, late, done }: Props) {
  const rejected = form.levels.find((level) => level.state === "rejected");
  return (
    <>
      {rejected && (
        <Strip tone="error">
          {rejected.name} không đồng ý: <span className="whitespace-pre-line">{rejected.comment}</span>
        </Strip>
      )}
      {late && <Strip tone="warn">{late}</Strip>}
      {done && form.status === "Hoàn thành" && <Strip tone="ok">{done}</Strip>}
    </>
  );
}
