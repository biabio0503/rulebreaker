import { useRef } from "react";
export function PanelSeparator({
  axis,
  label,
  value,
  min,
  max,
  reverse = false,
  change,
}: {
  axis: "x" | "y";
  label: string;
  value: number;
  min: number;
  max: number;
  reverse?: boolean;
  change: (n: number) => void;
}) {
  const start = useRef<{ pointer: number; size: number } | null>(null);
  const limit = (v: number) =>
    change(Math.max(min, Math.min(max, Math.round(v))));
  const direction = reverse ? -1 : 1;
  return (
    <div
      className={
        "rb-separator " + (axis === "x" ? (reverse ? "left" : "right") : "top")
      }
      role="separator"
      tabIndex={0}
      aria-label={label}
      aria-orientation={axis === "x" ? "vertical" : "horizontal"}
      aria-valuemin={min}
      aria-valuemax={max}
      aria-valuenow={value}
      aria-valuetext={value + "픽셀"}
      onKeyDown={(e) => {
        const decrease = axis === "x" ? "ArrowLeft" : "ArrowUp",
          increase = axis === "x" ? "ArrowRight" : "ArrowDown";
        if (e.key === decrease || e.key === increase) {
          e.preventDefault();
          limit(value + (e.key === increase ? 16 : -16) * direction);
        }
      }}
      onPointerDown={(e) => {
        if (e.button !== 0) return;
        start.current = {
          pointer: axis === "x" ? e.clientX : e.clientY,
          size: value,
        };
        e.currentTarget.setPointerCapture(e.pointerId);
      }}
      onPointerMove={(e) => {
        if (start.current && e.currentTarget.hasPointerCapture(e.pointerId)) {
          const pointer = axis === "x" ? e.clientX : e.clientY;
          limit(
            start.current.size + (pointer - start.current.pointer) * direction,
          );
        }
      }}
      onLostPointerCapture={() => {
        start.current = null;
      }}
    />
  );
}
