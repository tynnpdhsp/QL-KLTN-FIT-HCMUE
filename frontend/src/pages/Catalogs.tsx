import { Plus } from "lucide-react";
import { type FormEvent, useId, useState } from "react";
import { Button } from "../components/Button";
import { toast } from "../components/feedback";
import { Field } from "../components/Field";
import { TextInput } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { type Column, Table } from "../components/Table";
import { useLoad } from "../hooks/useLoad";
import { type Category, needed } from "../model/account";
import { get, post, put } from "../services/api";

interface CatalogProps {
  path: string;
  title: string;
  label: string;
}

interface FormProps extends CatalogProps {
  item?: Category;
  onClose: () => void;
  onDone: () => void;
}

function CategoryForm({ path, label, item, onClose, onDone }: FormProps) {
  const id = useId();
  const [name, setName] = useState(item?.name ?? "");
  const [failure, setFailure] = useState<string>();
  const [sending, setSending] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const error = needed(name, `tên ${label}`);
    setFailure(error);
    if (error) {
      return;
    }
    setSending(true);
    try {
      await (item ? put(`${path}/${item.id}`, { name }) : post(path, { name }));
      toast.ok(item ? `Đã đổi tên ${label}.` : `Đã thêm ${label}.`);
      onDone();
      onClose();
    } catch (reason) {
      setFailure((reason as Error).message);
      setSending(false);
    }
  }

  return (
    <Modal
      title={item ? `Sửa tên ${label}` : `Thêm ${label}`}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          <Button kind="primary" submit form={id} loading={sending}>
            {item ? "Lưu" : `Thêm ${label}`}
          </Button>
        </>
      }
    >
      <form id={id} noValidate onSubmit={(event) => void submit(event)}>
        <Field label={`Tên ${label}`} error={failure}>
          <TextInput
            value={name}
            onChange={(value) => {
              setName(value);
              setFailure(undefined);
            }}
          />
        </Field>
      </form>
    </Modal>
  );
}

function Catalog(props: CatalogProps) {
  const { path, title, label } = props;
  const items = useLoad(() => get<Category[]>(path), []);
  const [form, setForm] = useState<{ item?: Category }>();
  const columns: Column<Category>[] = [{ title: `Tên ${label}`, render: (row) => row.name }];

  return (
    <Panel
      title={title}
      extra={
        <Button icon={<Plus />} onClick={() => setForm({})}>
          Thêm {label}
        </Button>
      }
      flush
    >
      {items.error ? (
        <LoadError message={items.error} onRetry={items.reload} />
      ) : (
        <Table columns={columns} rows={items.data ?? []} loading={items.loading} empty={`Chưa có ${label} nào`} onOpen={(item) => setForm({ item })} />
      )}
      {form && <CategoryForm {...props} item={form.item} onClose={() => setForm(undefined)} onDone={items.reload} />}
    </Panel>
  );
}

export function Catalogs() {
  return (
    <>
      <PageHead title="Danh mục" note="Tên mới được dùng cho danh sách và biểu mẫu lập sau đó." />
      <div className="grid items-start gap-x-14 gap-y-9 lg:grid-cols-2">
        <Catalog path="majors" title="Ngành" label="ngành" />
        <Catalog path="departments" title="Bộ môn" label="bộ môn" />
      </div>
    </>
  );
}
