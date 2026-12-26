import { Search } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { useMe } from "../app/session";
import { Avatar } from "../components/Avatar";
import { Button } from "../components/Button";
import { FactStrip } from "../components/FactStrip";
import { TextInput } from "../components/inputs";
import { LoadError } from "../components/LoadError";
import { Modal } from "../components/Modal";
import { PageHead } from "../components/PageHead";
import { Panel } from "../components/Panel";
import { Strip } from "../components/Strip";
import { Cell, type Column, Table } from "../components/Table";
import { Tabs } from "../components/Tabs";
import { Tag } from "../components/Tag";
import { useLoad } from "../hooks/useLoad";
import { holdsTopic, type OpenTopics as OpenTopicsData, registrationText, type Topic } from "../model/topic";
import { get } from "../services/api";
import { matches } from "../utils/search";

const FILTERS = ["Tất cả", "Còn trống", "Đã có SV"] as const;
type Filter = (typeof FILTERS)[number];

const COLUMNS: Column<Topic>[] = [
  {
    title: "Đề tài",
    render: (row) => (
      <div className="min-w-0 sm:pr-6">
        <p className="text-[17px] leading-snug font-semibold text-pretty">{row.title}</p>
        <p className="mt-0.5 line-clamp-2 text-[15px] text-soft">{row.description}</p>
      </div>
    ),
  },
  {
    title: "GV ra đề tài",
    width: "27%",
    render: (row) => (
      <div className="flex items-center gap-3 max-sm:flex-row-reverse max-sm:text-right">
        <Avatar name={row.lecturer.name} />
        <Cell title={row.lecturer.name} note={row.department.name} />
      </div>
    ),
  },
  {
    title: "Đăng ký",
    align: "center",
    width: "13%",
    render: (row) => <Tag color={row.taken ? "gray" : "green"}>{registrationText(row)}</Tag>,
  },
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
  const found = topics
    .filter((topic) => matches(`${topic.title} ${topic.lecturer.name}`, query))
    .sort((a, b) => Number(a.taken) - Number(b.taken));

  return (
    <>
      <PageHead title="Danh sách đề tài" note={me.period ? `Năm học ${me.period.year}` : undefined} stacked>
        <div className="relative w-full sm:w-130 [&>input]:min-h-12 [&>input]:pl-11">
          <Search className="pointer-events-none absolute top-1/2 left-3.5 size-5 -translate-y-1/2 text-soft" />
          <TextInput type="search" aria-label="Tìm đề tài" placeholder="Tìm tên đề tài hoặc tên GV" value={query} onChange={setQuery} />
        </div>
      </PageHead>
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
        extra={
          <Tabs
            label="Đăng ký"
            items={FILTERS.map((value) => ({ value, label: value, count: open.data && pick(found, value).length }))}
            value={filter}
            onChange={setFilter}
          />
        }
        flush
      >
        {open.error ? (
          <LoadError message={open.error} onRetry={open.reload} />
        ) : (
          <Table
            key={`${filter} ${query}`}
            plain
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
