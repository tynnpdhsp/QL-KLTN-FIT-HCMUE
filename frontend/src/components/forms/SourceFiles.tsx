import { FileLink } from "../files";

interface Props {
  name: string;
  path: string;
  prefix?: string;
}

export function SourceFiles({ name, path, prefix = "" }: Props) {
  return (
    <span className="flex flex-wrap gap-x-5 gap-y-1">
      <FileLink href={`${path}/files/${prefix}docx`} name={`${name} .docx`} />
      <FileLink href={`${path}/files/${prefix}pdf`} name={`${name} .pdf`} />
    </span>
  );
}

export function OutlineFiles({ outline, hearing }: { outline: number; hearing: number }) {
  const path = `forms/${outline}`;
  return (
    <span className="block space-y-1">
      {hearing > 1 && <SourceFiles name="Bản nộp lại" path={path} prefix={`hearing_${hearing}_`} />}
      <SourceFiles name={hearing > 1 ? "Bản đầu" : "Đề cương"} path={path} />
    </span>
  );
}
