import { useState } from "react";
import { Link } from "react-router";
import { useMe } from "../app/session";
import { Button } from "../components/Button";
import { FactStrip } from "../components/FactStrip";
import { TextInput } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Segmented } from "../components/Segmented";
import { Strip } from "../components/Strip";
import { Cell, type Column, Table } from "../components/Table";
import { useLoad } from "../hooks/useLoad";
import { holdsTopic, type OpenTopics as OpenTopicsData, registrationText, type Topic } from "../model/topic";
import { get } from "../services/api";
import { matches } from "../utils/search";

const FILTERS = ["Tất cả", "Còn trống", "Đã có SV"] as const;
type Filter = (typeof FILTERS)[number];

const COLUMNS: Column<Topic>[] = [
  { title: "Đề tài", render: (row) => <Cell title={row.title} note={<span className="line-clamp-2">{row.description}</span>} /> },
  {
    title: "GV ra đề tài",
    width: "26%",
    render: (row) => (
      <div className="text-right sm:text-left">
        <Cell title={row.lecturer.name} note={row.lecturer.email} />
      </div>
    ),
  },
  { title: "Đăng ký", align: "center", width: "14%", render: registrationText },
];

function pick(topics: Topic[], filter: Filter): Topic[] {
  return filter === "Tất cả" ? topics : topics.filter((topic) => registrationText(topic) === filter);
}

function TopicDetail({ topic, registered, onClose }: { topic: Topic; registered: boolean; onClose: () => void }) {
  return (
    <Modal
      title={topic.title}
      onClose={onClose}
      footer={
        <>
          <Button onClick={onClose}>Đóng</Button>
          {!topic.taken && !registered && (
            <Button kind="primary" to={`/registration?topic=${topic.id}`}>
              Đăng ký đề tài này
            </Button>
          )}
        </>
      }
    >
      <FactStrip
        items={[
          { label: "GV ra đề tài", value: topic.lecturer.name },
          {
            label: "Email",
            value: (
              <a href={`mailto:${topic.lecturer.email}`} className="text-primary hover:underline">
                {topic.lecturer.email}
              </a>
            ),
          },
          { label: "Bộ môn phụ trách", value: topic.department.name },
          { label: "Đăng ký", value: registrationText(topic) },
          { label: "Mô tả", value: <p className="whitespace-pre-line">{topic.description}</p>, wide: true },
        ]}
      />
    </Modal>
  );
}

export function OpenTopics() {
  const me = useMe();
  const open = useLoad(() => get<OpenTopicsData>("topics/open"), []);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<Filter>("Tất cả");
  const [opened, setOpened] = useState<Topic>();
  const { topics = [], registration = null } = open.data ?? {};
  const registered = holdsTopic(registration);
  const found = topics.filter((topic) => matches(`${topic.title} ${topic.lecturer.name}`, query));

  return (
    <>
      <PageHead title="Danh sách đề tài" />
      {registered && (
        <div className="mb-5">
          <Strip>
            Bạn đã có phiếu đăng ký trong đợt này.{" "}
            <Link to="/registration" className="whitespace-nowrap text-primary hover:underline">
              Xem phiếu
            </Link>
          </Strip>
        </div>
      )}
      <Panel
        title={me.period && `Năm học ${me.period.year}`}
        extra={
          <>
            <div className="w-full sm:w-72">
              <TextInput
                type="search"
                aria-label="Tìm đề tài"
                placeholder="Tìm tên đề tài hoặc tên GV"
                value={query}
                onChange={setQuery}
              />
            </div>
            <Segmented
              label="Đăng ký"
              items={FILTERS.map((value) => ({ value, label: value, count: open.data && pick(found, value).length }))}
              value={filter}
              onChange={setFilter}
            />
          </>
        }
        flush
      >
        {open.error ? (
          <LoadError message={open.error} onRetry={open.reload} />
        ) : (
          <Table
            columns={COLUMNS}
            rows={pick(found, filter)}
            loading={open.loading}
            empty={topics.length === 0 ? "Chưa có đề tài nào được duyệt" : "Không tìm thấy đề tài phù hợp"}
            onOpen={setOpened}
          />
        )}
      </Panel>
      {opened && <TopicDetail topic={opened} registered={registered} onClose={() => setOpened(undefined)} />}
    </>
  );
}
