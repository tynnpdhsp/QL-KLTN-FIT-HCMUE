import { type FormEvent, useId, useState } from "react";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { FactStrip } from "../components/FactStrip";
import { confirm, toast } from "../components/feedback";
import { Field } from "../components/Field";
import { TextArea } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Segmented } from "../components/Segmented";
import { Strip } from "../components/Strip";
import { Cell, type Column, Table } from "../components/Table";
import { Tabs } from "../components/Tabs";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import type { Topic } from "../model/topic";
import { get, post } from "../services/api";

const FILTERS = ["Chờ duyệt", "Đã duyệt", "Không duyệt"] as const;
const RESULTS = ["Duyệt", "Không duyệt"] as const;

const COLUMNS: Column<Topic>[] = [
  { title: "Đề tài", render: (row) => <Cell title={row.title} note={row.lecturer.name} /> },
  { title: "SV đề xuất", width: "22%", render: (row) => row.student?.name ?? "–" },
  { title: "Trạng thái", align: "center", width: "18%", render: (row) => <StatusTag status={row.status} /> },
];

interface ReviewProps {
  topic: Topic;
  onClose: () => void;
  onDone: () => void;
}

function TopicFacts({ topic }: { topic: Topic }) {
  const waiting = topic.status === "Chờ duyệt";
  return (
    <FactStrip
      items={[
        { label: "GV ra đề tài", value: topic.lecturer.name },
        { label: "Trạng thái", value: <StatusTag status={topic.status} /> },
        ...(topic.student ? [{ label: "SV đề xuất", value: `${topic.student.name}, ${topic.student.code}`, wide: true }] : []),
        { label: "Mô tả", value: <p className="whitespace-pre-line">{topic.description}</p>, wide: true },
        ...(topic.comment
          ? [{ label: waiting ? "Ý kiến lần duyệt trước" : "Ý kiến của Bộ môn", value: <p className="whitespace-pre-line">{topic.comment}</p>, wide: true }]
          : []),
      ]}
    />
  );
}

function TopicReview({ topic, onClose, onDone }: ReviewProps) {
  const id = useId();
  const [result, setResult] = useState<(typeof RESULTS)[number]>("Duyệt");
  const [comment, setComment] = useState("");
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const approve = result === "Duyệt";
  const error = approve || comment.trim() ? undefined : "Hãy nhập ý kiến khi không duyệt.";

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (error) {
      return;
    }
    const seen = topic.student ? `Chỉ ${topic.student.name} thấy đề tài này.` : "SV sẽ thấy đề tài trong danh sách.";
    const agreed = await confirm({
      title: approve ? "Duyệt đề tài này?" : "Không duyệt đề tài này?",
      text: approve ? seen : "GV xem ý kiến, sửa đề tài rồi gửi lại.",
      action: "Gửi kết quả",
    });
    if (!agreed) {
      return;
    }
    setSending(true);
    try {
      await post(`topics/${topic.id}/review`, { approve, comment });
      toast.ok("Đã gửi kết quả duyệt.");
      onDone();
      onClose();
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title={topic.title}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          {topic.status === "Chờ duyệt" && (
            <Button kind="primary" submit form={id} loading={sending}>
              Gửi kết quả
            </Button>
          )}
        </>
      }
    >
      <TopicFacts topic={topic} />
      {topic.status === "Chờ duyệt" && (
        <form id={id} noValidate className="mt-5 space-y-5 border-t border-line-soft pt-5" onSubmit={(event) => void submit(event)}>
          {failure && <Strip tone="error">{failure}</Strip>}
          <div>
            <p className="mb-1.5">Kết quả</p>
            <div className="flex">
              <Segmented label="Kết quả" items={RESULTS.map((value) => ({ value, label: value }))} value={result} onChange={setResult} />
            </div>
          </div>
          <Field label="Ý kiến" hint={approve ? "Không bắt buộc khi duyệt." : undefined} error={checked ? error : undefined}>
            <TextArea rows={3} value={comment} onChange={setComment} />
          </Field>
        </form>
      )}
    </Modal>
  );
}

export function TopicReviews() {
  const me = useMe();
  const topics = useLoad(() => get<Topic[]>("topics/reviews"), []);
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>("Chờ duyệt");
  const [opened, setOpened] = useState<Topic>();
  const pick = (status: string) => (topics.data ?? []).filter((topic) => topic.status === status);

  return (
    <>
      <PageHead title="Duyệt đề tài" note={[me.department && `Bộ môn ${me.department.name}`, me.period && `năm học ${me.period.year}`].filter(Boolean).join(", ")} />
      <Panel
        extra={
          <Tabs
            label="Trạng thái"
            items={FILTERS.map((value) => ({ value, label: value, count: topics.data && pick(value).length }))}
            value={filter}
            onChange={setFilter}
          />
        }
        flush
      >
        {topics.error ? (
          <LoadError message={topics.error} onRetry={topics.reload} />
        ) : (
          <Table
            key={filter}
            columns={COLUMNS}
            rows={pick(filter)}
            loading={topics.loading}
            empty="Không có đề tài nào ở trạng thái này"
            onOpen={setOpened}
          />
        )}
      </Panel>
      {opened && <TopicReview topic={opened} onClose={() => setOpened(undefined)} onDone={topics.reload} />}
    </>
  );
}
