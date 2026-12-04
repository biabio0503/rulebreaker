import { useCallback, useEffect, useRef, useState } from "react";
import {
  api,
  type Project,
  type Revision,
  type RuleModel,
  type Validation,
} from "../api/client";
import { ApiError } from "../api/transport";
import {
  Badge,
  ErrorBox,
  Icon,
  Inspector,
  Intro,
  Metric,
  Panel,
} from "../components/UI";
import RuleForm from "./RuleForm";

const newPolicy: RuleModel = {
  schema_version: 1,
  id: "my-rules",
  actors: ["member"],
  state: {},
  reward: { min: 0, max: 100, initial: 0 },
  contribution: { work: { min: 0, max: 10, initial: 0 } },
  actions: [{ id: "participate", guard: true, effects: [] }],
  normal_actions: ["participate"],
  endpoint: true,
  terminal: false,
};
export default function Studio({
  project,
  revision,
  onSave,
  onDirty,
}: {
  project: Project;
  revision: Revision | null;
  onSave: (r: Revision) => void;
  onDirty: (v: boolean) => void;
}) {
  const [source, setSource] = useState(revision?.source || ""),
    [validated, setValidated] = useState<Validation | null>(null),
    [tab, setTab] = useState<"YAML" | "폼">(revision ? "YAML" : "폼"),
    [form, setForm] = useState<RuleModel>(revision?.ast || newPolicy),
    [formDirty, setFormDirty] = useState(false),
    [error, setError] = useState<unknown>(null),
    [busy, setBusy] = useState(false),
    [checking, setChecking] = useState(false);
  const editor = useRef<HTMLTextAreaElement>(null),
    gutter = useRef<HTMLDivElement>(null),
    seq = useRef(0);
  const validate = useCallback(async (value: string, signal?: AbortSignal) => {
    const n = ++seq.current;
    setChecking(true);
    try {
      const v = await api.validate(value, signal);
      if (seq.current === n && !signal?.aborted) {
        setValidated(v);
        setForm(v.ast);
        setError(null);
      }
    } catch (e) {
      if (seq.current === n && !signal?.aborted) {
        setError(e);
        setValidated(null);
      }
    } finally {
      if (seq.current === n && !signal?.aborted) setChecking(false);
    }
  }, []);
  useEffect(() => {
    if (!source) return;
    const ctl = new AbortController();
    const id = window.setTimeout(() => void validate(source, ctl.signal), 240);
    return () => {
      window.clearTimeout(id);
      ctl.abort();
    };
  }, [source, validate]);
  useEffect(() => {
    onDirty(formDirty || source !== (revision?.source || ""));
  }, [source, formDirty, revision, onDirty]);
  const renderForm = async () => {
    setBusy(true);
    try {
      const v = await api.render(form);
      setSource(v.source);
      setValidated(v);
      setForm(v.ast);
      setFormDirty(false);
      setError(null);
    } catch (e) {
      setError(e);
      setValidated(null);
    } finally {
      setBusy(false);
    }
  };
  const save = async () => {
    if (!validated || validated.source !== source || formDirty) return;
    setBusy(true);
    try {
      const r = await api.save(project.id, {
        source,
        parent_id: revision?.id ?? null,
      });
      onSave(r);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };
  const jump = (line: number, col = 1) => {
    setTab("YAML");
    window.setTimeout(() => {
      const box = editor.current;
      if (!box) return;
      const lines = source.split("\n"),
        pos =
          lines.slice(0, line - 1).reduce((sum, s) => sum + s.length + 1, 0) +
          col -
          1;
      box.focus();
      box.setSelectionRange(
        pos,
        pos + (lines[line - 1]?.length ?? 1) - col + 1,
      );
      box.scrollTop = Math.max(0, (line - 3) * 22);
    }, 0);
  };
  const current = validated?.source === source && !formDirty,
    model = current ? validated.ast : null;
  return (
    <div className="workarea">
      <main className="canvas">
        <Intro
          eyebrow="RULE AUTHORING / STUDIO"
          title="Rule Studio"
          description="상태, 행동, 보상을 편집하고 저장할 버전을 검증합니다."
          actions={
            <button
              className="primary"
              disabled={!current || busy || source === revision?.source}
              onClick={() => void save()}
            >
              <Icon name="branch" size={16} />
              버전 저장
            </button>
          }
        />
        <section className="editor-panel">
          <div className="editor-head">
            <span className="file-label">
              <Icon name="studio" size={17} />
              {revision?.ast.id || form.id}.yaml
            </span>
            <div className="segmented">
              {(["YAML", "폼"] as const).map((t) => (
                <button
                  key={t}
                  aria-pressed={tab === t}
                  disabled={
                    (t === "폼" && source !== "" && !current && tab !== "폼") ||
                    (t === "YAML" && formDirty)
                  }
                  onClick={() => setTab(t)}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>
          {tab === "YAML" ? (
            <div className="code-edit">
              <div className="gutter" ref={gutter} aria-hidden="true">
                {source.split("\n").map((_, i) => (
                  <div key={i}>{i + 1}</div>
                ))}
              </div>
              <textarea
                ref={editor}
                aria-label="YAML 소스"
                value={source}
                wrap="off"
                spellCheck={false}
                onScroll={(e) => {
                  if (gutter.current)
                    gutter.current.scrollTop = e.currentTarget.scrollTop;
                }}
                onChange={(e) => {
                  seq.current++;
                  setSource(e.target.value);
                  setValidated(null);
                  setError(null);
                }}
              />
            </div>
          ) : (
            <RuleForm
              model={form}
              onChange={(m) => {
                setForm(m);
                setFormDirty(true);
                setError(null);
              }}
            />
          )}
          <footer className="editor-foot">
            <span>
              {tab === "YAML"
                ? source.split("\n").length + " lines · UTF-8"
                : "구조화된 규칙 폼"}
            </span>
            {tab === "YAML" ? (
              <button
                onClick={() => void validate(source)}
                disabled={busy || checking}
              >
                검증
              </button>
            ) : (
              <div className="action-row">
                {formDirty && (
                  <button
                    onClick={() => {
                      if (window.confirm("폼 변경을 취소할까요?")) {
                        setFormDirty(false);
                        setError(null);
                        if (source) void validate(source);
                        else setForm(newPolicy);
                      }
                    }}
                  >
                    폼 변경 취소
                  </button>
                )}
                <button onClick={() => void renderForm()} disabled={busy}>
                  폼 반영
                </button>
              </div>
            )}
          </footer>
        </section>
        {error !== null && (
          <div className="section">
            <ErrorBox error={error} />
            {error instanceof ApiError && error.line && (
              <button onClick={() => jump(error.line!, error.column)}>
                오류 위치로 이동 · {error.line}행 {error.column}열
              </button>
            )}
          </div>
        )}
        <Panel
          title="보호 시나리오"
          trail={<span className="count">{revision?.goldens.length || 0}</span>}
        >
          {revision?.goldens.length ? (
            revision.goldens.map((g) => (
              <div className="scenario" key={g.id}>
                <Icon name="verify" size={15} />
                <div>
                  <strong>{g.id}</strong>
                  <small>{g.intent}</small>
                </div>
              </div>
            ))
          ) : (
            <p className="inset muted">보호 시나리오가 없습니다.</p>
          )}
        </Panel>
      </main>
      <Inspector>
        <h3>모델 검증</h3>
        <Badge tone={error ? "bad" : current ? "good" : "warn"}>
          {error
            ? "수정 필요"
            : checking
              ? "검증 중"
              : current
                ? "검증 통과"
                : "검증 대기"}
        </Badge>
        <Metric name="프로젝트" value={project.name} />
        <Metric
          name="버전 SHA"
          value={revision?.sha256.slice(0, 10) || "저장 전"}
        />
        {model && (
          <>
            <hr />
            <h3>규칙 구조</h3>
            <Metric name="참여자" value={model.actors.length} />
            <Metric name="상태 변수" value={Object.keys(model.state).length} />
            <Metric name="행동" value={model.actions.length} />
            <Metric
              name="기여 항목"
              value={Object.keys(model.contribution).length}
            />
            <hr />
            <h3>행동으로 이동</h3>
            {model.actions.map((a, i) => {
              const span = validated?.spans.find(
                (s) => s.path.join(".") === "actions." + i + ".id",
              );
              return (
                <button
                  className="source-link"
                  key={a.id}
                  disabled={!span}
                  onClick={() => span && jump(span.line, span.column)}
                >
                  <span>{a.id}</span>
                  <small>L{span?.line}</small>
                </button>
              );
            })}
          </>
        )}
      </Inspector>
    </div>
  );
}
