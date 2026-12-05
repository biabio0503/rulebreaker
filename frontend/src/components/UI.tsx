import type { ReactNode } from "react";

const shapes = {
  expand: "M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6",
  dashboard: "M3 3h7v8H3z M14 3h7v4h-7z M3 15h7v6H3z M14 11h7v10h-7z",
  studio: "m8 6-6 6 6 6 m8-12 6 6-6 6 m-3-15-3 18",
  simulator: "M6 3v18l15-9z",
  hunter: "M11 3a8 8 0 1 0 .1 0 M17 17l5 5",
  replay: "M5 7a8 8 0 1 1-1 8 M4 2v6h6",
  graph:
    "M3 4h5v5H3z M16 3h5v5h-5z M12 16h5v5h-5z M8 6l8-1 M6 9l7 7 M18 8l-3 8",
  patch: "m4 16 11-11 5 5L9 21z M14 6l4 4",
  verify: "m12 2 8 4v6q0 6-8 10-8-4-8-10V6z m-4 10 3 3 5-6",
  history: "M3 12a9 9 0 1 0 3-7 M3 2v5h5 M12 6v6l4 2",
  report: "M5 2h10l4 4v16H5z M14 2v5h5 M8 11h8 M8 15h8 M8 19h5",
  folder: "M3 5h6l2 2h10v13H3z",
  box: "m12 2 9 5-9 5-9-5z M3 7v10l9 5 9-5V7 M12 12v10",
  club: "M4 21v-3c0-4 3-6 7-6s7 2 7 6v3 M7 6a4 4 0 1 0 8 0 4 4 0 1 0-8 0 M17 3c4 0 5 7 1 8 M19 14c2 1 3 3 3 6",
  quest:
    "m12 2 8 4v6c0 5-4 8-8 10-4-2-8-5-8-10V6z m0 5 1.5 3 3.5.5-2.5 2.5.5 3.5-3-1.5-3 1.5.5-3.5L7 10.5l3.5-.5z",
  volunteer:
    "M2 14h4l3 3h4l4-4q4-2 5 0l-8 8H7l-5-3z M10 11C2 6 9 0 12 5c3-5 10 1 2 6l-2 2z",
  plus: "M12 4v16 M4 12h16",
  arrow: "M4 12h15m-6-6 6 6-6 6",
  check: "m4 12 5 5L20 6",
  layers: "m12 3 10 5-10 5L2 8z M2 12l10 5 10-5 M2 16l10 5 10-5",
  server: "M3 4h18v7H3z M3 14h18v7H3z M6 7h1 M6 17h1",
  branch: "M6 4v16 M6 12q12 1 12-7 M4 3h4v3H4z M16 2h4v4h-4z M4 18h4v4H4z",
  chevron: "m8 5 7 7-7 7",
  book: "M12 6q-5-4-10-1v14q5-3 10 1 5-4 10-1V5q-5-3-10 1z M12 6v14",
};
export type IconName = keyof typeof shapes;
export function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.65"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={shapes[name]} />
    </svg>
  );
}
export function Badge({
  children,
  tone = "neutral",
}: {
  children: ReactNode;
  tone?: "neutral" | "good" | "warn" | "bad" | "cyan";
}) {
  return <span className={"badge " + tone}>{children}</span>;
}
export function Inspector({ children }: { children: ReactNode }) {
  return (
    <aside className="inspector" aria-label="컨텍스트 검사기">
      <div className="rail-title">
        <Icon name="layers" size={16} /> Inspector
      </div>
      {children}
    </aside>
  );
}
export function Metric({ name, value }: { name: string; value: ReactNode }) {
  return (
    <div className="kv">
      <span>{name}</span>
      <strong>{value}</strong>
    </div>
  );
}
export function Panel({
  title,
  children,
  trail,
}: {
  title: string;
  children: ReactNode;
  trail?: ReactNode;
}) {
  return (
    <section className="panel">
      <header className="panel-head">
        <h2>{title}</h2>
        {trail}
      </header>
      {children}
    </section>
  );
}
export function Intro({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow: string;
  title: string;
  description: string;
  actions?: ReactNode;
}) {
  return (
    <header className="intro">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actions}
    </header>
  );
}
export function ErrorBox({ error }: { error: unknown }) {
  return (
    <div role="alert" className="error-box">
      {error instanceof Error ? error.message : String(error)}
    </div>
  );
}
export function Empty({
  title,
  children,
}: {
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className="empty">
      <Icon name="folder" size={25} />
      <strong>{title}</strong>
      {children && <p>{children}</p>}
    </div>
  );
}
export function formatDate(value: string) {
  return new Intl.DateTimeFormat("ko-KR", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}
