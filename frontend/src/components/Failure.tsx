import { useEffect, useRef } from "react";
import { Strip } from "./Strip";

export function Failure({ text }: { text: string }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    void box.current?.scrollIntoView({ block: "nearest" });
  }, [text]);
  return (
    <div ref={box}>
      <Strip tone="error">{text}</Strip>
    </div>
  );
}
