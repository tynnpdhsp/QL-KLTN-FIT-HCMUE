import { type FormEvent, useState } from "react";
import { Button } from "../components/Button";
import { toast } from "../components/feedback";
import { Field } from "../components/Field";
import { NumberInput } from "../components/inputs";
import { PageHead } from "../components/PageHead";
import { PageState } from "../components/PageState";
import { Panel } from "../components/Panel";
import { Strip } from "../components/Strip";
import { useLoad } from "../hooks/useLoad";
import { isScore } from "../model/ballot";
import { isWithin } from "../model/period";
import { MAX_QUOTA, RANKS, type Regulation } from "../model/regulation";
import { get, post } from "../services/api";
import { date } from "../utils/format";

const TITLE = "Mức quy định";
const WHOLE = `Hãy nhập số nguyên từ 1 đến ${MAX_QUOTA}.`;

interface FormProps {
  regulation: Regulation | null;
  onSaved: (regulation: Regulation) => void;
}

function RegulationForm({ regulation, onSaved }: FormProps) {
  const [limits, setLimits] = useState<(number | null)[]>(() => RANKS.map((rank) => regulation?.quotas.find((item) => item.rank === rank)?.max_students ?? null));
  const [paid, setPaid] = useState(regulation?.max_paid_topics ?? null);
  const [score, setScore] = useState(regulation?.pass_score ?? null);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const isQuota = (value: number | null) => isWithin(value, 1, MAX_QUOTA);
  const isValidScore = score !== null && isScore(score);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (!limits.every(isQuota) || !isQuota(paid) || !isValidScore) {
      return;
    }
    setSending(true);
    setFailure(undefined);
    try {
      const quotas = RANKS.map((rank, index) => ({ rank, max_students: limits[index] }));
      onSaved(await post<Regulation>("regulations", { quotas, max_paid_topics: paid, pass_score: score }));
      toast.ok("Đã lưu mức quy định.");
    } catch (reason) {
      setFailure((reason as Error).message);
    } finally {
      setSending(false);
    }
  }

  return (
    <form noValidate className="max-w-220 space-y-6" onSubmit={(event) => void submit(event)}>
      {failure && <Strip tone="error">{failure}</Strip>}
      <Panel title="Số SV tối đa mỗi GV được hướng dẫn trong một năm học">
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {RANKS.map((rank, index) => (
            <Field key={rank} label={rank} error={checked && !isQuota(limits[index] ?? null) ? WHOLE : undefined}>
              <NumberInput value={limits[index] ?? null} onChange={(value) => setLimits(limits.with(index, value))} />
            </Field>
          ))}
        </div>
      </Panel>
      <Panel title="Thù lao và điểm">
        <div className="grid gap-5 sm:grid-cols-2">
          <Field
            label="Số đề tài tối đa được thanh toán"
            hint="Tính cho mỗi GV trong một năm học."
            error={checked && !isQuota(paid) ? WHOLE : undefined}
          >
            <NumberInput value={paid} onChange={setPaid} />
          </Field>
          <Field
            label="Mức điểm đạt của khóa luận"
            hint="Theo quy chế đào tạo của trường."
            error={checked && !isValidScore ? "Hãy nhập điểm từ 0 đến 10, tối đa một số lẻ." : undefined}
          >
            <NumberInput value={score} onChange={setScore} />
          </Field>
        </div>
      </Panel>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="text-soft">Số liệu của các đợt khóa luận đã kết thúc không đổi.</p>
        <Button kind="primary" submit loading={sending}>
          Lưu
        </Button>
      </div>
    </form>
  );
}

export function Regulations() {
  const loaded = useLoad(() => get<Regulation | null>("regulations"), []);
  const [saved, setSaved] = useState<Regulation>();
  const regulation = saved ?? loaded.data;

  if (regulation === undefined) {
    return <PageState title={TITLE} error={loaded.error} onRetry={loaded.reload} />;
  }
  return (
    <>
      <PageHead title={TITLE} note={regulation ? `Áp dụng từ ${date(regulation.effective_on)}` : "Chưa đặt mức nào"} />
      <RegulationForm regulation={regulation} onSaved={setSaved} />
    </>
  );
}
