import { readYamlFile, yamlSelection } from "../readYaml";
import { downloadText } from "../download";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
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
} from "../components/UI";
import RuleForm from "./RuleForm";
import GoldenEditor from "./GoldenEditor";
import SemanticPanel from "./SemanticPanel";
import BoardPanel from "./BoardPanel";

import { formYaml, type ItemPath } from "../formYaml";
import YamlEditor from "./YamlEditor";
import Rulebook from "./Rulebook";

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
type FormSource = { text: string; problem?: unknown };
type FormSnapshot = { model: RuleModel; yaml: FormSource };
const blankSource = formYaml("", null, newPolicy);

export default function Studio({
  project,
  revision,
  onSave,
  onDirty,
  sourceLine,
  onSimulate,
}: {
  project: Project;
  revision: Revision | null;
  onSave: (r: Revision) => void;
  onDirty: (v: boolean) => void;
  sourceLine: number | null;
  onSimulate: () => void;
}) {
  const [goldens, setGoldens] = useState(revision?.goldens || []);
  const changedGoldens =
    JSON.stringify(goldens) !== JSON.stringify(revision?.goldens || []);
  const completeGoldens =
    goldens.every((g) => g.id.trim() && g.intent.trim()) &&
    new Set(goldens.map((g) => g.id)).size === goldens.length;
  const [focusPath, setFocusPath] = useState<(string | number)[] | null>(null);
  const [query, setQuery] = useState("");
  const [source, setSource] = useState(revision?.source || ""),
    [validated, setValidated] = useState<Validation | null>(null),
    [tab, setTab] = useState<"YAML" | "폼">(revision ? "YAML" : "폼"),
    [form, setForm] = useState<RuleModel>(revision?.ast || newPolicy),
    [pendingForm, setPendingForm] = useState<FormSource | null>(null),
    [error, setError] = useState<unknown>(null),
    [busy, setBusy] = useState(false),
    [checking, setChecking] = useState(false);
  const [lastValid, setLastValid] = useState<RuleModel | null>(
    revision?.ast ?? null,
  );
  const formDirty = pendingForm !== null;
  const history = useRef<{ past: FormSnapshot[]; future: FormSnapshot[] }>({
    past: [],
    future: [],
  });
  const editEpoch = useRef(0);
  const importSequence = useRef(0);
  const [editorDocument, setEditorDocument] = useState(0);
  const imported = useRef<HTMLInputElement>(null);
  const sourceChanged = useRef(false);
  const editor = useRef<HTMLTextAreaElement>(null),
    seq = useRef(0);
  const acceptedSource = useRef<string | null>(null);
  const validate = useCallback(
    async (value: string, signal?: AbortSignal, fromForm = false) => {
      const n = ++seq.current;
      setChecking(true);
      try {
        const v = await api.validate(value, signal);
        if (seq.current === n && !signal?.aborted) {
          if (fromForm) {
            setSource(value);
            setPendingForm(null);
          }
          acceptedSource.current = value;
          setValidated(v);
          setForm(v.ast);
          setLastValid(v.ast);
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
    },
    [],
  );
  useEffect(() => {
    if (
      formDirty ||
      (!source && !sourceChanged.current) ||
      acceptedSource.current === source
    )
      return;
    const ctl = new AbortController();
    const id = window.setTimeout(() => void validate(source, ctl.signal), 240);
    return () => {
      window.clearTimeout(id);
      ctl.abort();
    };
  }, [source, formDirty, validate]);
  useEffect(() => {
    onDirty(formDirty || changedGoldens || source !== (revision?.source || ""));
  }, [source, formDirty, changedGoldens, revision, onDirty]);
  const draftSource = pendingForm ?? {
    text: source || (sourceChanged.current ? "" : blankSource),
  };
  const preview = draftSource.text;
  useEffect(() => {
    if (!formDirty || tab !== "폼" || draftSource.problem) return;
    const ctl = new AbortController();
    const timer = window.setTimeout(
      () => void validate(preview, ctl.signal, true),
      350,
    );
    return () => {
      window.clearTimeout(timer);
      ctl.abort();
    };
  }, [preview, draftSource.problem, formDirty, tab, validate]);

  const editForm = (
    next: RuleModel,
    removed?: ItemPath,
    restored?: FormSource,
  ) => {
    editEpoch.current++;
    if (!restored)
      history.current = {
        past: [
          ...history.current.past.slice(-24),
          { model: form, yaml: draftSource },
        ],
        future: [],
      };
    seq.current++;
    setChecking(false);
    setForm(next);
    try {
      setPendingForm(
        restored ?? { text: formYaml(draftSource.text, form, next, removed) },
      );
    } catch (problem) {
      setPendingForm({ text: draftSource.text, problem });
    }
    setError(null);
  };
  const moveHistory = (undo: boolean) => {
    const { past, future } = history.current;
    const target = (undo ? past : future).pop();
    if (target) {
      (undo ? future : past).push({ model: form, yaml: draftSource });
      editForm(target.model, undefined, target.yaml);
    }
  };
  const save = async () => {
    if (!validated || validated.source !== source || formDirty) return;
    setBusy(true);
    try {
      const r = await api.save(project.id, {
        source,
        parent_id: revision?.id ?? null,
        goldens,
      });
      setGoldens(r.goldens);
      onSave(r);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };
  const replaceSource = (value: string) => {
    editEpoch.current++;
    setFocusPath(null);
    if (value === source && !formDirty && validated?.source === source) {
      setTab("YAML");
      return;
    }
    seq.current++;
    acceptedSource.current = null;
    sourceChanged.current = true;
    history.current = { past: [], future: [] };
    setChecking(false);
    setSource(value);
    setPendingForm(null);
    setValidated(null);
    setError(null);
    setTab("YAML");
  };
  const lines = useMemo(
    () => source.split(/\r\n|[\r\n\u0085\u2028\u2029]/),
    [source],
  );
  const jump = (line: number, col = 1, path?: (string | number)[]) => {
    const matching = validated?.spans
      .filter((span) => span.line === line)
      .sort(
        (a, b) =>
          Math.abs(a.column - col) - Math.abs(b.column - col) ||
          b.path.length - a.path.length,
      );
    setFocusPath(path ?? matching?.[0]?.path ?? null);
    setTab("YAML");
    window.setTimeout(() => {
      const box = editor.current;
      if (!box) return;
      const selection = yamlSelection(box.value, line, col);
      if (!selection) return;
      box.focus();
      box.setSelectionRange(...selection);
      box.scrollTop = Math.max(0, (line - 3) * 22);
    }, 0);
  };
  useEffect(() => {
    if (sourceLine) jump(sourceLine);
  }, [sourceLine]);
  const current = validated?.source === source && !formDirty,
    model = current ? validated.ast : null;

  const displayedSource = tab === "폼" ? preview : source;
  const download = () =>
    downloadText(
      (form.id || "rules") + ".yaml",
      displayedSource,
      "application/yaml;charset=utf-8",
    );
  const importFile = async (file?: File) => {
    if (!file) return;
    const version = editEpoch.current;
    const request = ++importSequence.current;
    try {
      const raw = await readYamlFile(file);
      if (request !== importSequence.current) return;
      if (version !== editEpoch.current) {
        setError(
          new Error(
            "파일을 읽는 동안 규칙이 변경되었습니다. 현재 편집을 확인한 뒤 다시 가져오세요.",
          ),
        );
        return;
      }
      if (
        (formDirty || source !== (revision?.source ?? "")) &&
        !window.confirm("현재 편집 중인 규칙을 이 YAML 파일로 바꿀까요?")
      )
        return;
      setEditorDocument((v) => v + 1);
      replaceSource(raw);
    } catch (error) {
      if (request === importSequence.current) setError(error);
    }
  };
  return (
    <div className="workarea">
      <main className="canvas">
        <Intro
          eyebrow="RULE AUTHORING / STUDIO"
          title="Rule Studio"
          description="상태, 행동, 보상을 편집하고 저장할 버전을 검증합니다."
          actions={
            <div className="action-row">
              {revision && (
                <button onClick={onSimulate}>저장한 버전 시뮬레이션</button>
              )}
              <button
                className="primary"
                disabled={
                  !current ||
                  busy ||
                  !completeGoldens ||
                  (source === revision?.source && !changedGoldens)
                }
                onClick={() => void save()}
              >
                <Icon name="branch" size={16} />
                버전 저장
              </button>
            </div>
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
                    busy ||
                    (t === "폼" &&
                      (source !== "" || sourceChanged.current) &&
                      !current &&
                      tab !== "폼")
                  }
                  onClick={() => {
                    if (
                      t === "YAML" &&
                      (formDirty || (!source && !sourceChanged.current))
                    )
                      replaceSource(draftSource.problem ? source : preview);
                    else setTab(t);
                  }}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>
          {tab === "YAML" ? (
            <YamlEditor
              key={editorDocument}
              source={source}
              readOnly={busy}
              invalid={error instanceof ApiError && !current}
              editor={editor}
              onChange={replaceSource}
            />
          ) : (
            <fieldset className="form-busy" disabled={busy}>
              <RuleForm
                key={focusPath?.join(".") ?? "form"}
                model={form}
                focusPath={focusPath}
                onChange={editForm}
              />
            </fieldset>
          )}
          {tab === "폼" && !!form.patch_allowlist?.length && (
            <p className="inset">
              YAML 전용 항목 <code>patch_allowlist</code> · 기존 파일에 있는{" "}
              {form.patch_allowlist.length}개 항목을 유지합니다.
              <button
                onClick={() => {
                  const line = validated?.spans.find(
                    (s) =>
                      s.path.length === 1 && s.path[0] === "patch_allowlist",
                  );
                  if (current && line) jump(line.line, line.column, line.path);
                  else replaceSource(draftSource.problem ? source : preview);
                }}
              >
                YAML에서 열기
              </button>
            </p>
          )}
          <div className="form-toolbar">
            {focusPath?.length && tab === "YAML" && current ? (
              <button onClick={() => setTab("폼")}>
                폼에서 {focusPath.join(".")} 열기
              </button>
            ) : null}
            <input
              hidden
              ref={imported}
              type="file"
              accept=".yaml,.yml,application/yaml,text/yaml"
              aria-label="YAML 가져오기"
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = "";
                void importFile(file);
              }}
            />
            <button disabled={busy} onClick={() => imported.current?.click()}>
              YAML 가져오기
            </button>
            <button
              disabled={
                !displayedSource || (tab === "폼" && !!draftSource.problem)
              }
              onClick={download}
            >
              YAML 내보내기
            </button>
            {tab === "폼" && (
              <>
                <button
                  disabled={!history.current.past.length || busy}
                  onClick={() => moveHistory(true)}
                >
                  실행 취소
                </button>
                <button
                  disabled={!history.current.future.length || busy}
                  onClick={() => moveHistory(false)}
                >
                  다시 실행
                </button>
              </>
            )}
          </div>
          {tab === "폼" && (
            <details className="form-preview">
              <summary>실시간 YAML 미리보기</summary>
              <p>
                폼에서 바꾼 규칙을 원문에 반영합니다. 유지한 항목의 주석은 해당
                항목과 함께 저장됩니다.
              </p>
              <pre>{preview}</pre>
            </details>
          )}
          {revision && displayedSource !== revision.source && (
            <details className="revision-compare">
              <summary>저장한 버전과 비교</summary>
              <div>
                <div>
                  <h4>저장한 규칙</h4>
                  <pre>{revision.source}</pre>
                </div>
                <div>
                  <h4>편집 중인 규칙</h4>
                  <pre>{displayedSource}</pre>
                </div>
              </div>
            </details>
          )}
          <footer className="editor-foot">
            <span>
              {tab === "YAML"
                ? lines.length + " lines · UTF-8"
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
                        setPendingForm(null);
                        setError(null);
                        if (source) void validate(source);
                        else setForm(lastValid ?? newPolicy);
                      }
                    }}
                  >
                    폼 변경 취소
                  </button>
                )}
                <button
                  onClick={() => {
                    if (!current && !draftSource.problem)
                      void validate(preview, undefined, true);
                  }}
                  disabled={busy}
                >
                  폼 반영
                </button>
              </div>
            )}
          </footer>
        </section>
        {tab === "폼" && !!draftSource.problem && (
          <ErrorBox error={draftSource.problem} />
        )}
        {error !== null && (
          <div className="section">
            <ErrorBox error={error} />
            {error instanceof ApiError && !!error.path.length && (
              <p>
                입력 위치 <code>{error.path.join(" → ")}</code>
              </p>
            )}
            {tab === "YAML" && !current && lastValid && (
              <details>
                <summary>마지막 정상 모델 확인</summary>
                <Rulebook model={lastValid} />
              </details>
            )}
            {tab === "YAML" && error instanceof ApiError && error.line && (
              <button onClick={() => jump(error.line!, error.column)}>
                오류 위치로 이동 · {error.line}행 {error.column}열
              </button>
            )}
          </div>
        )}
        {(tab === "폼" || model) && (
          <Rulebook model={tab === "폼" ? form : model!} />
        )}
        <SemanticPanel
          projectId={project.id}
          revisionId={revision?.id}
          source={source}
          model={model}
          onJump={jump}
        />
        <BoardPanel source={source} ready={Boolean(current)} onJump={jump} />
        <GoldenEditor
          rows={goldens}
          model={model}
          disabled={busy || !current}
          onChange={setGoldens}
        />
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
            <label className="field">
              변수·규칙명 찾기
              <input
                list="rule-symbols"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </label>
            <datalist id="rule-symbols">
              {[
                ...Object.keys(model.state),
                ...model.actions.map((a) => a.id),
                ...Object.keys(model.contribution),
              ].map((name, i) => (
                <option key={i} value={name} />
              ))}
            </datalist>
            {query.trim() && (
              <div>
                {lines
                  .flatMap((text, i) => {
                    const start = text.indexOf(query.trim());
                    return start < 0
                      ? []
                      : [
                          {
                            text,
                            line: i + 1,
                            col: [...text.slice(0, start)].length + 1,
                          },
                        ];
                  })
                  .slice(0, 100)
                  .map((hit) => (
                    <button
                      className="source-link"
                      key={hit.line}
                      onClick={() => jump(hit.line, hit.col)}
                    >
                      <small>L{hit.line}</small>
                      <span>{hit.text.trim().slice(0, 64)}</span>
                    </button>
                  ))}
              </div>
            )}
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
