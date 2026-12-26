import { Pencil, Plus, Trash2 } from "lucide-react";
import { type FormEvent, useId, useState } from "react";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { FactStrip } from "../components/FactStrip";
import { confirm, toast } from "../components/feedback";
import { Field } from "../components/Field";
import { Select, TextArea, TextInput } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Strip } from "../components/Strip";
import { Cell, type Column, Table } from "../components/Table";
import { Tabs } from "../components/Tabs";
import { StatusTag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { registrationText, type StudentBrief, type Topic } from "../model/topic";
import type { Department } from "../model/user";
import { get, post, put, remove } from "../services/api";

const MAX_TITLE = 500;
const FILTERS = ["Tất cả", "Chờ duyệt", "Đã duyệt", "Không duyệt"] as const;
type Filter = (typeof FILTERS)[number];

const COLUMNS: Column<Topic>[] = [
  {
    title: "Đề tài",
    render: (row) => (
      <Cell title={row.title} note={row.student ? `${row.department.name} · SV đề xuất: ${row.student.name}` : row.department.name} />
    ),
  },
  { title: "Trạng thái", align: "center", width: "18%", render: (row) => <StatusTag status={row.status} /> },
  { title: "Đăng ký", align: "center", width: "16%", render: registrationText },
];

function pick(topics: Topic[], filter: Filter): Topic[] {
  return filter === "Tất cả" ? topics : topics.filter((topic) => topic.status === filter);
}

function titleError(title: string): string | undefined {
  if (!title.trim()) {
    return "Hãy nhập tên đề tài.";
  }
  return title.trim().length > MAX_TITLE ? `Tên đề tài dài tối đa ${MAX_TITLE} ký tự.` : undefined;
}

interface DetailProps {
  topic: Topic;
  onClose: () => void;
  onEdit: () => void;
  onDone: () => void;
}

function TopicDetail({ topic, onClose, onEdit, onDone }: DetailProps) {
  const [sending, setSending] = useState(false);

  async function withdraw() {
    const agreed = await confirm({
      title: "Gỡ đề tài này?",
      text: "SV không còn thấy đề tài trong danh sách.",
      action: "Gỡ đề tài",
      danger: true,
    });
    if (!agreed) {
      return;
    }
    setSending(true);
    try {
      await remove(`topics/${topic.id}`);
      toast.ok("Đã gỡ đề tài.");
      onDone();
      onClose();
    } catch (reason) {
      toast.error((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title={topic.title}
      onClose={onClose}
      footer={
        topic.taken ? (
          <>
            <p className="mr-auto self-center text-soft">Đề tài đang có phiếu đăng ký.</p>
            <Button onClick={onClose}>Đóng</Button>
          </>
        ) : (
          <>
            <Button icon={<Trash2 />} loading={sending} onClick={() => void withdraw()}>
              Gỡ
            </Button>
            <Button kind="primary" icon={<Pencil />} disabled={sending} onClick={onEdit}>
              Sửa
            </Button>
          </>
        )
      }
    >
      <FactStrip
        items={[
          { label: "Bộ môn phụ trách", value: topic.department.name },
          { label: "Trạng thái", value: <StatusTag status={topic.status} /> },
          ...(topic.student ? [{ label: "SV đề xuất", value: `${topic.student.name}, ${topic.student.code}`, wide: true }] : []),
          { label: "Mô tả", value: <p className="whitespace-pre-line">{topic.description}</p>, wide: true },
          ...(topic.comment ? [{ label: "Ý kiến của Bộ môn", value: <p className="whitespace-pre-line">{topic.comment}</p>, wide: true }] : []),
        ]}
      />
    </Modal>
  );
}

interface NewTopicFieldsProps {
  departmentId: number | null;
  studentId: number | null;
  error?: string;
  onDepartment: (id: number | null) => void;
  onStudent: (id: number | null) => void;
}

function NewTopicFields({ departmentId, studentId, error, onDepartment, onStudent }: NewTopicFieldsProps) {
  const departments = useLoad(() => get<Department[]>("departments"), []);
  const students = useLoad(() => get<StudentBrief[]>("topics/students"), []);
  return (
    <>
      <Field label="Bộ môn phụ trách" error={departments.error ?? error}>
        <Select
          options={(departments.data ?? []).map((item) => ({ value: item.id, label: item.name }))}
          value={departmentId}
          onChange={onDepartment}
          placeholder="Chọn bộ môn"
        />
      </Field>
      <Field label="SV đề xuất (không bắt buộc)" hint="Chọn SV thì chỉ SV đó thấy đề tài." error={students.error}>
        <Select
          options={(students.data ?? []).map((item) => ({ value: item.id, label: `${item.name}, ${item.code}` }))}
          value={studentId}
          onChange={onStudent}
          placeholder="Không có"
        />
      </Field>
    </>
  );
}

interface Draft {
  title: string;
  description: string;
  department_id: number | null;
  student_id: number | null;
}

async function save(draft: Draft, topic?: Topic): Promise<string> {
  if (!topic) {
    await post("topics", draft);
    return "Đã thêm đề tài.";
  }
  await put(`topics/${topic.id}`, { title: draft.title, description: draft.description });
  if (topic.status !== "Không duyệt") {
    return "Đã lưu đề tài.";
  }
  await post(`topics/${topic.id}/resubmit`);
  return "Đã gửi lại đề tài.";
}

interface FormProps {
  topic?: Topic;
  onClose: () => void;
  onDone: () => void;
}

function TopicForm({ topic, onClose, onDone }: FormProps) {
  const me = useMe();
  const id = useId();
  const [title, setTitle] = useState(topic?.title ?? "");
  const [description, setDescription] = useState(topic?.description ?? "");
  const [departmentId, setDepartmentId] = useState(me.department?.id ?? null);
  const [studentId, setStudentId] = useState<number | null>(null);
  const [checked, setChecked] = useState(false);
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);
  const resending = topic?.status === "Không duyệt";
  const errors = {
    title: titleError(title),
    description: description.trim() ? undefined : "Hãy nhập mô tả đề tài.",
    department: topic || departmentId ? undefined : "Hãy chọn bộ môn phụ trách.",
  };
  const shown: Partial<typeof errors> = checked ? errors : {};

  async function submit(event: FormEvent) {
    event.preventDefault();
    setChecked(true);
    if (errors.title || errors.description || errors.department) {
      return;
    }
    if (resending && !(await confirm({ title: "Gửi lại đề tài này?", text: "Bộ môn sẽ duyệt lại đề tài.", action: "Gửi lại" }))) {
      return;
    }
    setSending(true);
    try {
      toast.ok(await save({ title, description, department_id: departmentId, student_id: studentId }, topic));
      onDone();
      onClose();
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title={topic ? "Sửa đề tài" : "Thêm đề tài"}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" submit form={id} loading={sending}>
            {resending ? "Lưu và gửi lại" : topic ? "Lưu" : "Thêm đề tài"}
          </Button>
        </>
      }
    >
      <form id={id} noValidate className="space-y-5" onSubmit={(event) => void submit(event)}>
        {failure && <Strip tone="error">{failure}</Strip>}
        {resending && topic.comment && <Strip tone="warn">Ý kiến của Bộ môn: {topic.comment}</Strip>}
        <Field label="Tên đề tài" error={shown.title}>
          <TextInput value={title} onChange={setTitle} />
        </Field>
        <Field label="Mô tả" error={shown.description}>
          <TextArea rows={5} value={description} onChange={setDescription} />
        </Field>
        {!topic && (
          <NewTopicFields
            departmentId={departmentId}
            studentId={studentId}
            error={shown.department}
            onDepartment={setDepartmentId}
            onStudent={setStudentId}
          />
        )}
      </form>
    </Modal>
  );
}

export function MyTopics() {
  const me = useMe();
  const topics = useLoad(() => get<Topic[]>("topics/mine"), []);
  const [filter, setFilter] = useState<Filter>("Tất cả");
  const [opened, setOpened] = useState<Topic>();
  const [form, setForm] = useState<{ topic?: Topic }>();
  const rows = topics.data ?? [];

  return (
    <>
      <PageHead title="Đề tài của tôi" note={me.period ? `Năm học ${me.period.year}` : undefined}>
        <Button kind="primary" icon={<Plus />} onClick={() => setForm({})}>
          Thêm đề tài
        </Button>
      </PageHead>
      <Panel
        extra={
          <Tabs
            label="Trạng thái"
            items={FILTERS.map((value) => ({ value, label: value, count: topics.data && pick(rows, value).length }))}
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
            rows={pick(rows, filter)}
            loading={topics.loading}
            empty={filter === "Tất cả" ? "Bạn chưa có đề tài nào" : "Không có đề tài nào ở trạng thái này"}
            onOpen={setOpened}
          />
        )}
      </Panel>
      {opened && (
        <TopicDetail
          topic={opened}
          onClose={() => setOpened(undefined)}
          onEdit={() => {
            setForm({ topic: opened });
            setOpened(undefined);
          }}
          onDone={topics.reload}
        />
      )}
      {form && <TopicForm topic={form.topic} onClose={() => setForm(undefined)} onDone={topics.reload} />}
    </>
  );
}
