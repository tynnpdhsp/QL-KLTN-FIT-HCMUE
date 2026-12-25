import { Eraser, Smartphone } from "lucide-react";
import { type PointerEvent, useEffect, useRef, useState } from "react";
import { Button } from "./Button";
import { useField } from "./Field";
import { PhoneSigning } from "./PhoneSigning";

const INK = "#11265c";
const MARGIN = 8;

interface Point {
  x: number;
  y: number;
}

interface Box {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

function widen(box: Box | null, { x, y }: Point): Box {
  return {
    left: Math.min(box?.left ?? x, x),
    top: Math.min(box?.top ?? y, y),
    right: Math.max(box?.right ?? x, x),
    bottom: Math.max(box?.bottom ?? y, y),
  };
}

function crop(canvas: HTMLCanvasElement, box: Box, ratio: number): string {
  const left = Math.max(0, Math.floor((box.left - MARGIN) * ratio));
  const top = Math.max(0, Math.floor((box.top - MARGIN) * ratio));
  const copy = document.createElement("canvas");
  copy.width = Math.min(canvas.width, Math.ceil((box.right + MARGIN) * ratio)) - left;
  copy.height = Math.min(canvas.height, Math.ceil((box.bottom + MARGIN) * ratio)) - top;
  copy.getContext("2d")?.drawImage(canvas, -left, -top);
  return copy.toDataURL("image/png");
}

interface Props {
  onChange: (image: string | null) => void;
  subject?: string;
  height?: number;
}

export function SignaturePad({ onChange, subject, height = 170 }: Props) {
  const field = useField();
  const canvas = useRef<HTMLCanvasElement>(null);
  const last = useRef<Point | null>(null);
  const box = useRef<Box | null>(null);
  const ratio = useRef(1);
  const [signed, setSigned] = useState(false);
  const [received, setReceived] = useState<string>();
  const [phoning, setPhoning] = useState(false);

  useEffect(() => {
    const element = canvas.current;
    const pen = element?.getContext("2d");
    if (!element || !pen) {
      return;
    }
    ratio.current = Math.min(window.devicePixelRatio || 1, 2);
    element.width = element.clientWidth * ratio.current;
    element.height = height * ratio.current;
    pen.scale(ratio.current, ratio.current);
    pen.lineWidth = 2.6;
    pen.lineCap = "round";
    pen.lineJoin = "round";
    pen.strokeStyle = INK;
  }, []);

  function place(event: PointerEvent<HTMLCanvasElement>): Point {
    const element = event.currentTarget;
    const edge = element.getBoundingClientRect();
    const stretch = element.width / ratio.current / edge.width;
    return { x: (event.clientX - edge.left) * stretch, y: event.clientY - edge.top };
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
    box.current = widen(widen(box.current, last.current), next);
    last.current = next;
    setSigned(true);
  }

  function stop() {
    if (last.current && box.current && canvas.current) {
      onChange(crop(canvas.current, box.current, ratio.current));
    }
    last.current = null;
  }

  function clear() {
    const element = canvas.current;
    element?.getContext("2d")?.clearRect(0, 0, element.width, element.height);
    box.current = null;
    setReceived(undefined);
    setSigned(false);
    onChange(null);
  }

  function receive(image: string) {
    setReceived(image);
    setSigned(true);
    setPhoning(false);
    onChange(image);
  }

  return (
    <div className={`relative rounded-control border bg-white ${field["aria-invalid"] ? "border-danger" : "border-line"}`}>
      <canvas
        ref={canvas}
        aria-label="Ô ký"
        style={{ height }}
        className="block w-full cursor-crosshair touch-none"
        onPointerDown={start}
        onPointerMove={draw}
        onPointerUp={stop}
        onPointerCancel={stop}
      />
      {received && (
        <div className="absolute inset-0 flex items-center justify-center rounded-control bg-white p-6">
          <img src={received} alt="Chữ ký gửi từ điện thoại" className="max-h-full max-w-full" />
        </div>
      )}
      {signed ? (
        <div className="absolute top-1.5 right-1.5">
          <Button kind="text" icon={<Eraser />} onClick={clear}>
            Ký lại
          </Button>
        </div>
      ) : (
        <>
          <p className="pointer-events-none absolute inset-0 flex items-center justify-center text-hint">Ký vào ô này</p>
          {subject && (
            <div className="absolute right-1.5 bottom-1.5 hidden pointer-fine:block">
              <Button kind="text" icon={<Smartphone />} onClick={() => setPhoning(true)}>
                Ký trên điện thoại
              </Button>
            </div>
          )}
        </>
      )}
      {phoning && subject && <PhoneSigning subject={subject} onSigned={receive} onClose={() => setPhoning(false)} />}
    </div>
  );
}
