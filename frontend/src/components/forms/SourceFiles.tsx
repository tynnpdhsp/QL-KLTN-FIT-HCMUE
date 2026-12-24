import { FileLink } from "../files";

export function SourceFiles({ name, path }: { name: string; path: string }) {
  return (
    <span className="flex flex-wrap gap-x-5 gap-y-1">
      <FileLink href={`${path}/files/docx`} name={`${name} .docx`} />
      <FileLink href={`${path}/files/pdf`} name={`${name} .pdf`} />
    </span>
  );
}
