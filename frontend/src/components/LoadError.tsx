import { Button } from "./Button";
import { Strip } from "./Strip";

export function LoadError({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="p-4 sm:p-6">
      <Strip tone="error">
        <div className="flex flex-wrap items-center justify-between gap-3">
          {message}
          <Button onClick={onRetry}>Thử lại</Button>
        </div>
      </Strip>
    </div>
  );
}
