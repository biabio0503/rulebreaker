import { useEffect, useRef, useState, type ReactNode } from "react";
import { api, type Job } from "../api/client";
import { isRunning } from "../api/hunt";
import { Badge, ErrorBox, Inspector, Intro } from "../components/UI";
import type { ScreenProps } from "../workspace";

export function useResource<T>(
  key: string | null,
  fetcher: (signal: AbortSignal) => Promise<T>,
) {
  const [snapshot, setSnapshot] = useState<{
    key: string;
    data?: T;
    error?: unknown;
  } | null>(null);
  const [attempt, setAttempt] = useState(0);
  const load = useRef(fetcher);
  load.current = fetcher;
  useEffect(() => {
    if (!key) return;
    const ctl = new AbortController();
    load
      .current(ctl.signal)
      .then((data) => {
        if (!ctl.signal.aborted) setSnapshot({ key, data });
      })
      .catch((error: unknown) => {
        if (!ctl.signal.aborted) setSnapshot({ key, error });
      });
    return () => ctl.abort();
  }, [key, attempt]);
  const current = snapshot?.key === key ? snapshot : null;
  return {
    data: current?.data,
    error: current?.error,
    loading: !!key && !current,
    retry: () => {
      setSnapshot(null);
      setAttempt((v) => v + 1);
    },
  };
}

export function useAction() {
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  return {
    error,
    busy,
    act: async (fn: () => Promise<void>) => {
      if (lock.current) return;
      lock.current = true;
      setError(null);
      setBusy(true);
      try {
        await fn();
      } catch (cause) {
        setError(cause);
      } finally {
        lock.current = false;
        setBusy(false);
      }
    },
  };
}

export function useReviewJob(
  props: ScreenProps,
  field: "patch" | "verification",
) {
  const { revision, runs, selection, setSelection } = props;
  const kind = field === "patch" ? "patch" : "verify";
  const jobs = runs.filter(
    (r) => r.revision_id === revision.id && r.kind === kind,
  );
  const selected =
    selection[field]?.revision_id === revision.id ? selection[field] : null;
  const id = selected?.id ?? jobs[0]?.id;
  const [error, setError] = useState<unknown>(null);
  const [retry, setRetry] = useState(0);
  const refresh = useRef(props.refreshRuns);
  refresh.current = props.refreshRuns;
  useEffect(() => {
    setError(null);
    if (!id || (selected && !isRunning(selected))) return;
    const ctl = new AbortController();
    let timer: number;
    const poll = async () => {
      try {
        const job = await api.job(id, ctl.signal);
        if (ctl.signal.aborted) return;
        setSelection((v) => ({ ...v, [field]: job }));
        if (isRunning(job)) timer = window.setTimeout(poll, 350);
        else await refresh.current();
      } catch (e) {
        if (!ctl.signal.aborted) setError(e);
      }
    };
    void poll();
    return () => {
      ctl.abort();
      window.clearTimeout(timer);
    };
  }, [field, id, selected?.status, setSelection, retry]);
  const save = (job: Job) => setSelection((v) => ({ ...v, [field]: job }));
  return {
    job: selected,
    jobs,
    save,
    error,
    retry: () => setRetry((n) => n + 1),
  };
}

export function Shell({
  title,
  description,
  icon,
  rail,
  children,
}: {
  title: string;
  description: string;
  icon: string;
  rail: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="workarea">
      <main className="canvas review-canvas">
        <Intro eyebrow={icon} title={title} description={description} />
        {children}
      </main>
      <Inspector>{rail}</Inspector>
    </div>
  );
}
export function Problem({
  error,
  retry,
}: {
  error: unknown;
  retry?: () => void;
}) {
  return error == null ? null : (
    <div>
      <ErrorBox error={error} />
      {retry && <button onClick={retry}>다시 불러오기</button>}
    </div>
  );
}
export function Status({ value }: { value: string }) {
  return (
    <Badge
      tone={
        ["PASS", "COMPLETE"].includes(value)
          ? "good"
          : ["FAIL", "FAILED"].includes(value)
            ? "bad"
            : "warn"
      }
    >
      {value}
    </Badge>
  );
}
export function Sources({
  left,
  right,
  leftTitle,
  rightTitle,
}: {
  left: string;
  right: string;
  leftTitle: string;
  rightTitle: string;
}) {
  return (
    <details className="source-compare">
      <summary>YAML 원문 비교</summary>
      <div className="review-columns">
        {[
          [leftTitle, left],
          [rightTitle, right],
        ].map(([title, text]) => (
          <label key={title} className="field">
            {title}
            <textarea readOnly value={text} spellCheck={false} />
          </label>
        ))}
      </div>
    </details>
  );
}
export const short = (id: string | null | undefined) => id?.slice(0, 10) || "—";
export function Value({ value }: { value: unknown }) {
  const text = typeof value === "string" ? value : JSON.stringify(value);
  return <code className="review-value">{text ?? "—"}</code>;
}
