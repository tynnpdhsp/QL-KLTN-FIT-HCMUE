import { PageHead } from "./PageHead";
import { Panel } from "./Panel";

export function ComingSoon({ title }: { title: string }) {
  return (
    <>
      <PageHead title={title} />
      <Panel>
        <p className="py-10 text-center text-soft">Đang làm</p>
      </Panel>
    </>
  );
}
