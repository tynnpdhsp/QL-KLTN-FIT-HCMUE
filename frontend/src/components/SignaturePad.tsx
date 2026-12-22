import { Eraser } from "lucide-react";
import { type PointerEvent, useEffect, useRef, useState } from "react";
import { Button } from "./Button";

const HEIGHT = 170;
const INK = "#11265c";

export function SignaturePad({ onChange }: { onChange: (image: string | null) => void }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const last = useRef<{ x: number; y: number } | null>(null);
  const [signed, setSigned] = useState(false);

  useEffect(() => {
    const element = canvas.current;
    const pen = element?.getContext("2d");
    if (!element || !pen) {
      return;
    }
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    element.width = element.clientWidth * ratio;
    element.height = HEIGHT * ratio;
    pen.scale(ratio, ratio);
    pen.lineWidth = 2.6;
    pen.lineCap = "round";
    pen.lineJoin = "round";
    pen.strokeStyle = INK;
  }, []);

  function place(event: PointerEvent<HTMLCanvasElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    return { x: event.clientX - box.left, y: event.clientY - box.top };
  }

  function start(event: PointerEvent<HTMLCanvasElement>) {
    event.currentTarget.setPointerCapture(event.pointerId);
    last.current = place(event);
  }

  function draw(event: PointerEvent<HTMLCanvasElement>) {
    const pen = canvas.current?.getContext("2d");
    if (!last.current || !pen) {
      return;
    }
    const next = place(event);
    pen.beginPath();
    pen.moveTo(last.current.x, last.current.y);
    pen.lineTo(next.x, next.y);
    pen.stroke();
    last.current = next;
    setSigned(true);
  }

  function stop() {
    if (last.current && signed) {
      onChange(canvas.current?.toDataURL("image/png") ?? null);
    }
    last.current = null;
  }

  function clear() {
    const element = canvas.current;
    element?.getContext("2d")?.clearRect(0, 0, element.width, element.height);
    setSigned(false);
    onChange(null);
  }

  return (
    <div className="relative rounded-control border border-line bg-white">
      <canvas
        ref={canvas}
        aria-label="Ô ký"
        style={{ height: HEIGHT }}
        className="block w-full cursor-crosshair touch-none"
        onPointerDown={start}
        onPointerMove={draw}
        onPointerUp={stop}
        onPointerCancel={stop}
      />
      {signed ? (
        <div className="absolute top-1.5 right-1.5">
          <Button kind="text" icon={<Eraser />} onClick={clear}>
            Ký lại
          </Button>
        </div>
      ) : (
        <p className="pointer-events-none absolute inset-0 flex items-center justify-center text-hint">Ký vào ô này</p>
      )}
    </div>
  );
}
