import { LoaderCircle } from "lucide-react";
import { LoadError } from "./LoadError";
import { PageHead } from "./PageHead";

interface Props {
  title: string;
  note?: string;
  error: string | undefined;
  onRetry: () => void;
}

export function PageState({ title, note, error, onRetry }: Props) {
  return (
    <>
      <PageHead title={title} note={note} />
      {error ? (
        <LoadError message={error} onRetry={onRetry} />
      ) : (
        <LoaderCircle className="mx-auto my-12 size-6 animate-spin text-soft opacity-100 transition-opacity delay-300 starting:opacity-0" aria-label="Đang tải" />
      )}
    </>
  );
}
