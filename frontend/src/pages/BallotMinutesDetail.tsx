import { useState } from "react";
import { useParams } from "react-router";
import { Button } from "../components/Button";
import { Field } from "../components/Field";
import { Defence, TallyStrip } from "../components/forms/BallotContent";
import { FormAside } from "../components/forms/FormAside";
import { FormContent } from "../components/forms/FormContent";
import { FormNotices } from "../components/forms/FormNotices";
import { FormSheet, Section } from "../components/forms/FormSheet";
import { SignSection } from "../components/forms/SignSection";
import { NumberInput } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Cell, type Column, Table } from "../components/Table";
import { useLoad } from "../hooks/useLoad";
import { type Ballot, type BallotForm, isScore, MAX_BALLOTS, tally } from "../model/ballot";
import { isEditable } from "../model/form";
import { isWithin } from "../model/period";
import { get, post, put } from "../services/api";

const isWrong = ({ score }: Ballot) => score !== null && !isScore(score);
const isMissing = ({ valid, score }: Ballot) => valid && score === null;

interface BallotsProps {
  ballots: Ballot[];
  onChange: (ballots: Ballot[]) => void;
  checked: boolean;
}

function Ballots({ ballots, onChange, checked }: BallotsProps) {
  const set = (id: number, part: Partial<Ballot>) => onChange(ballots.map((item) => (item.member_id === id ? { ...item, ...part } : item)));
  const missing = checked && ballots.some(isMissing) ? "Hãy nhập điểm hoặc ghi phiếu không hợp lệ." : undefined;
  const none = checked && ballots.every((item) => !item.valid) ? "Biên bản cần ít nhất một phiếu hợp lệ." : undefined;
  const error = ballots.some(isWrong) ? "Điểm phải từ 0 đến 10, tối đa một chữ số thập phân." : (missing ?? none);
  const columns: Column<Ballot>[] = [
    { title: "Thành viên hội đồng", render: (row) => <Cell title={row.name} note={row.duty} /> },
    {
      title: "Điểm",
      align: "center",
      width: "20%",
      render: (row) => (
        <div className="w-24 sm:mx-auto">
          <NumberInput
            aria-label={`Điểm của ${row.name}`}
            aria-invalid={isWrong(row) || (checked && isMissing(row))}
            disabled={!row.valid}
            maxLength={5}
            value={row.score}
            onChange={(score) => set(row.member_id, { score })}
          />
        </div>
      ),
    },
    {
      title: "Không\u00a0hợp\u00a0lệ",
      align: "center",
      width: "25%",
      render: (row) => (
        <input
          type="checkbox"
          aria-label={`Phiếu của ${row.name} không hợp lệ`}
          className="size-5 cursor-pointer align-middle accent-primary"
          checked={!row.valid}
          onChange={(event) => set(row.member_id, { valid: !event.target.checked, score: null })}
        />
      ),
    },
  ];
  return (
    <div className="-mx-4 border-t border-line-soft sm:-mx-6 sm:[--edge:24px]">
      <Table columns={columns} rows={ballots} rowKey={(row) => row.member_id} empty="Hội đồng chưa có thành viên" />
      {error && <p className="border-t border-line-soft px-4 pt-3 text-[15px] text-danger sm:px-6">{error}</p>}
    </div>
  );
}

interface EditorProps {
  form: BallotForm;
  path: string;
  onChange: (form: BallotForm) => void;
}

function Editor({ form, path, onChange }: EditorProps) {
  const { content } = form;
  const [ballots, setBallots] = useState(content.ballots);
  const [issued, setIssued] = useState(content.issued);
  const [unused, setUnused] = useState(content.unused);
  const [checked, setChecked] = useState(false);
  const result = tally(ballots);
  const head = ballots.find((item) => item.ballot_duty === "Trưởng ban")?.name;

  const isCount = (value: number | null) => value === null || isWithin(value, 0, MAX_BALLOTS);
  const few = checked && issued !== null && issued < result.valid ? "Số phiếu đã phát không được ít hơn số phiếu hợp lệ." : undefined;
  function countError(value: number | null, name: string): string | undefined {
    if (!isCount(value)) {
      return `Số phiếu phải từ 0 đến ${MAX_BALLOTS}.`;
    }
    return checked && value === null ? `Hãy nhập số phiếu ${name}.` : undefined;
  }

  const savable = !ballots.some(isWrong) && isCount(issued) && isCount(unused);
  const valid = savable && !ballots.some(isMissing) && result.valid > 0 && issued !== null && unused !== null && issued >= result.valid;

  async function save() {
    const parts = ballots.map(({ member_id, score, valid: ok }) => ({ member_id, score, valid: ok }));
    onChange(await put<BallotForm>(path, { issued, unused, ballots: parts }));
  }

  return (
    <>
      <Section title="Phiếu chấm">
        <Ballots ballots={ballots} onChange={setBallots} checked={checked} />
      </Section>
      <Section title="Kết quả">
        <div className="space-y-5">
          <div className="grid gap-5 sm:grid-cols-2">
            <Field label="Số phiếu đã phát" error={countError(issued, "đã phát") ?? few}>
              <NumberInput value={issued} onChange={setIssued} />
            </Field>
            <Field label="Số phiếu không dùng" error={countError(unused, "không dùng")}>
              <NumberInput value={unused} onChange={setUnused} />
            </Field>
          </div>
          <TallyStrip {...result} />
        </div>
      </Section>
      <SignSection
        action="Gửi biên bản"
        title="Gửi biên bản này?"
        text={`Biên bản được chuyển tới Trưởng ban kiểm phiếu ${head ?? ""}. Bạn chỉ sửa được khi biên bản bị trả về.`}
        done="Đã gửi biên bản."
        valid={valid}
        savable={savable}
        onCheck={() => setChecked(true)}
        onSave={save}
        onSend={async (signature) => {
          onChange(await post<BallotForm>(`${path}/submit`, { signature }));
          window.scrollTo(0, 0);
        }}
      />
    </>
  );
}

export function BallotMinutesDetail() {
  const { id } = useParams();
  const path = `ballots/${id}`;
  const loaded = useLoad(() => get<BallotForm>(path), [id]);
  const [changed, setChanged] = useState<BallotForm>();
  const form = changed ?? loaded.data;

  if (loaded.error) {
    return (
      <Panel flush>
        <LoadError message={loaded.error} onRetry={loaded.reload} />
      </Panel>
    );
  }
  if (!form) {
    return null;
  }
  return (
    <>
      <PageHead title="Biên bản kiểm phiếu" note={`${form.code}, SV ${form.student.name}`}>
        <Button to="/ballots">Danh sách khóa luận</Button>
      </PageHead>
      <div className="mb-5 space-y-3 empty:hidden">
        <FormNotices form={form} done="Biên bản đã được Trưởng ban kiểm phiếu đồng ý." />
      </div>
      <div className="grid items-start gap-5 lg:grid-cols-[2fr_1fr]">
        <FormSheet form={form}>
          {isEditable(form) ? (
            <>
              <Defence form={form} />
              <Editor key={form.status} form={form} path={path} onChange={setChanged} />
            </>
          ) : (
            <FormContent form={form} />
          )}
        </FormSheet>
        <FormAside form={form} />
      </div>
    </>
  );
}
