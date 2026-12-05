import { useWorkbench, WorkspaceSlot } from "../workbench/context";
import { SavedGraph } from "../workbench/SavedGraph";
import { RuleExplorer } from "../workbench/authoring/RuleExplorer";
import "../workbench/authoring/authoring.css";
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
import {
  DraftRegistration,
  mayLeaveDraft,
  ruleProblem,
  RuleProblem,
} from "./formDrafts";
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
  const workspace = useWorkbench();
  const seededSource = revision?.source ?? workspace?.seed?.source ?? "";
  const [conflict, setConflict] = useState<Revision | null>(null);
  const [rejectedImport, setRejectedImport] = useState<{
    name: string;
    source?: string;
    error: unknown;
  } | null>(null);
  const [goldens, setGoldens] = useState(revision?.goldens || []);
  const changedGoldens =
    JSON.stringify(goldens) !== JSON.stringify(revision?.goldens || []);
  const completeGoldens =
    goldens.every((g) => g.id.trim() && g.intent.trim()) &&
    new Set(goldens.map((g) => g.id)).size === goldens.length;
  const [focusPath, setFocusPath] = useState<(string | number)[] | null>(null);
  const [query, setQuery] = useState("");
  const [source, setSource] = useState(seededSource),
    [validated, setValidated] = useState<Validation | null>(null),
    [tab, setTab] = useState<"YAML" | "폼">(seededSource ? "YAML" : "폼"),
    [form, setForm] = useState<RuleModel>(revision?.ast || newPolicy),
    [pendingForm, setPendingForm] = useState<FormSource | null>(null),
    [error, setError] = useState<unknown>(null),
    [busy, setBusy] = useState(false),
    [checking, setChecking] = useState(false);
  const [lastValid, setLastValid] = useState<RuleModel | null>(
    revision?.ast ?? null,
  );
  const formDirty = pendingForm !== null;
  // A new embedded check has required fields that start empty. Keep its YAML
  // preview editable until it can be compiled, including across form tabs.
  const unfinishedCheck =
    formDirty &&
    form.obligations?.find(
      (p) =>
        !lastValid?.obligations?.some((old) => old.id === p.id) &&
        (!p.source.trim() ||
          (typeof p.expect === "string" && !p.expect.trim())),
    );
  const checkHint = unfinishedCheck
    ? "새 검증 조건의 근거 문장과 필수 식을 입력해 주세요."
    : undefined;
  const history = useRef<{ past: FormSnapshot[]; future: FormSnapshot[] }>({
    past: [],
    future: [],
  });
  const editEpoch = useRef(0);
  const [inputDrafts, setInputDrafts] = useState<Record<string, string>>({});
  const hint = Object.values(inputDrafts)[0];
  const register = useCallback((id: string, message: string | null) => {
    editEpoch.current++;
    setInputDrafts((previous) => {
      const next = { ...previous };
      if (message) next[id] = message;
      else delete next[id];
      return next;
    });
  }, []);
  const [typing, setTyping] = useState(false);
  const [composing, setComposing] = useState(false);
  const [explicit, setExplicit] = useState(false);
  const fieldError =
    tab === "폼" && formDirty && error instanceof ApiError && error.status < 500
      ? error
      : null;
  const importSequence = useRef(0);
  useEffect(
    () => () => {
      importSequence.current++;
      seq.current++;
    },
    [],
  );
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
    onDirty(
      !!hint ||
        formDirty ||
        changedGoldens ||
        source !== (revision?.source || ""),
    );
  }, [source, hint, formDirty, changedGoldens, revision, onDirty]);
  const draftSource = pendingForm ?? {
    text: source || (sourceChanged.current ? "" : blankSource),
  };
  const preview = draftSource.text;
  useEffect(() => {
    if (
      checkHint ||
      composing ||
      !formDirty ||
      tab !== "폼" ||
      draftSource.problem
    )
      return;
    const ctl = new AbortController();
    const timer = window.setTimeout(
      () => void validate(preview, ctl.signal, true),
      350,
    );
    return () => {
      window.clearTimeout(timer);
      ctl.abort();
    };
  }, [
    preview,
    draftSource.problem,
    formDirty,
    tab,
    validate,
    composing,
    checkHint,
  ]);

  const editForm = (
    next: RuleModel,
    removed?: ItemPath,
    restored?: FormSource,
  ) => {
    editEpoch.current++;
    setExplicit(false);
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
  const save = async (parentId: string | null = revision?.id ?? null) => {
    if (
      !validated ||
      validated.source !== source ||
      hint ||
      formDirty ||
      !completeGoldens
    )
      return;
    setBusy(true);
    try {
      const r = await api.save(project.id, {
        source,
        parent_id: parentId,
        goldens,
      });
      setGoldens(r.goldens);
      setConflict(null);
      setError(null);
      onSave(r);
    } catch (e) {
      setError(e);
      if (workspace && e instanceof ApiError && e.code === "STALE_PARENT") {
        setConflict(null);
        try {
          const latest = await api.project(project.id);
          if (latest.head_id) setConflict(await api.revision(latest.head_id));
        } catch (readError) {
          setError(readError);
        }
      }
    } finally {
      setBusy(false);
    }
  };
  const replaceSource = (value: string) => {
    editEpoch.current++;
    setFocusPath(null);
    workspace?.selectPath(null);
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
    if (!mayLeaveDraft(hint)) return;
    if (formDirty) {
      if (draftSource.problem) return;
      replaceSource(preview);
    }
    const matching = validated?.spans
      .filter((span) => span.line === line)
      .sort(
        (a, b) =>
          Math.abs(a.column - col) - Math.abs(b.column - col) ||
          b.path.length - a.path.length,
      );
    const selected = path ?? matching?.[0]?.path ?? null;
    setFocusPath(selected);
    workspace?.selectPath(selected);
    workspace?.setTab("editor");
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
  const current = validated?.source === source && !formDirty && !hint,
    model = current ? validated.ast : null;

  const displayedSource = tab === "폼" ? preview : source;
  const download = () => {
    if (!current) return;
    downloadText(
      (form.id || "rules") + ".yaml",
      displayedSource,
      "application/yaml;charset=utf-8",
    );
  };
  const importFile = async (file?: File) => {
    if (!file) return;
    const version = editEpoch.current;
    const request = ++importSequence.current;
    function reject(reason: unknown, raw?: string) {
      if (request !== importSequence.current || !file) return;
      if (workspace) {
        setRejectedImport({ name: file.name, source: raw, error: reason });
        workspace.setTab("editor");
      } else {
        setError(reason);
      }
    }
    try {
      const raw = await readYamlFile(file);
      if (request !== importSequence.current) return;
      let compiled: Validation | undefined;
      if (workspace) {
        try {
          compiled = await api.validate(raw);
        } catch (reason) {
          reject(reason, raw);
          return;
        }
      }
      if (request !== importSequence.current) return;
      if (version !== editEpoch.current) {
        reject(
          new Error(
            "파일을 읽는 동안 규칙이 변경되었습니다. 현재 편집을 확인한 뒤 다시 가져오세요.",
          ),
          raw,
        );
        return;
      }
      if (
        (hint || formDirty || source !== (revision?.source ?? "")) &&
        !window.confirm("현재 편집 중인 규칙을 이 YAML 파일로 바꿀까요?")
      )
        return;
      setRejectedImport(null);
      workspace?.setTab("editor");
      setEditorDocument((v) => v + 1);
      replaceSource(raw);
      if (compiled) {
        acceptedSource.current = raw;
        setValidated(compiled);
        setForm(compiled.ast);
        setLastValid(compiled.ast);
      }
    } catch (error) {
      reject(error);
    }
  };
  const selectedSourcePath = workspace?.selectedPath;
  const selectedLine =
    current && selectedSourcePath
      ? validated.spans.find(
          (span) =>
            span.path.length === selectedSourcePath.length &&
            span.path.every((part, i) => part === selectedSourcePath[i]),
        )?.line
      : undefined;
  const saveReason = busy
    ? "저장 중입니다."
    : !current
      ? hint || checkHint || "현재 규칙의 모델 검증이 필요합니다."
      : !completeGoldens
        ? "실행 시나리오의 이름과 의도를 확인하세요."
        : source === revision?.source && !changedGoldens
          ? "저장할 변경 사항이 없습니다."
          : "";
  const saveButton = (
    <button
      className={workspace ? "" : "primary"}
      title={saveReason || "현재 규칙과 실행 시나리오를 새 판본으로 저장"}
      disabled={Boolean(saveReason)}
      onClick={() => void save()}
    >
      <Icon name="branch" size={16} />
      버전 저장
    </button>
  );
  const fileTools = (
    <>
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
        disabled={!current}
        title={
          hint || (!current ? "현재 규칙의 모델 검증이 필요합니다." : undefined)
        }
        onClick={download}
      >
        YAML 내보내기
      </button>
    </>
  );
  const editArea = (
    <>
      <section className="editor-panel">
        <div className="editor-head">
          <span className="file-label">
            <Icon name="studio" size={17} />
            {model?.id ?? lastValid?.id ?? form.id}.yaml
          </span>
          <div className="segmented" aria-label="규칙 편집 방식">
            {(["YAML", "폼"] as const).map((t) => (
              <button
                key={t}
                aria-pressed={tab === t}
                disabled={
                  busy ||
                  (t === "YAML" && !!draftSource.problem) ||
                  (t === "폼" &&
                    (source !== "" || sourceChanged.current) &&
                    !current &&
                    tab !== "폼")
                }
                onClick={() => {
                  if (t !== tab && !mayLeaveDraft(hint)) return;
                  setTyping(false);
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
            searchable={!!workspace}
            selectedLine={selectedLine}
          />
        ) : (
          <fieldset
            className="form-busy"
            disabled={busy}
            onChange={(e) => {
              editEpoch.current++;
              if (
                e.target instanceof HTMLTextAreaElement ||
                (e.target instanceof HTMLInputElement &&
                  ["text", "number"].includes(e.target.type))
              )
                setTyping(true);
            }}
            onBlurCapture={() => setTyping(false)}
            onCompositionStart={() => {
              seq.current++;
              setComposing(true);
            }}
            onCompositionEnd={() => setComposing(false)}
          >
            <DraftRegistration.Provider value={register}>
              <RuleForm
                key={JSON.stringify([focusPath, editorDocument])}
                model={form}
                focusPath={focusPath}
                onChange={editForm}
                pendingHint={hint}
                issue={!typing && !hint ? fieldError : null}
              />
            </DraftRegistration.Provider>
            {(hint || checkHint) && <p role="status">{hint || checkHint}</p>}
          </fieldset>
        )}
        {tab === "폼" && !!form.patch_allowlist?.length && (
          <p className="inset">
            YAML 전용 항목 <code>patch_allowlist</code> · 기존 파일에 있는{" "}
            {form.patch_allowlist.length}개 항목을 유지합니다.
            <button
              onClick={() => {
                const line = validated?.spans.find(
                  (s) => s.path.length === 1 && s.path[0] === "patch_allowlist",
                );
                if (current && line) jump(line.line, line.column, line.path);
                else if (mayLeaveDraft(hint))
                  replaceSource(draftSource.problem ? source : preview);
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
          {!workspace && fileTools}
          {tab === "폼" && (
            <>
              <button
                disabled={!history.current.past.length || !!hint || busy}
                onClick={() => moveHistory(true)}
              >
                실행 취소
              </button>
              <button
                disabled={!history.current.future.length || !!hint || busy}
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
                      seq.current++;
                      setEditorDocument((n) => n + 1);
                      setTyping(false);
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
                  setExplicit(true);
                  setTyping(false);
                  if (!hint && !draftSource.problem && !composing)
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
    </>
  );
  const problems = (
    <>
      {tab === "폼" && !!draftSource.problem && (
        <ErrorBox error={draftSource.problem} />
      )}
      {explicit && fieldError && !typing && !hint && (
        <div className="rb-editor-problems">
          <strong>규칙 검증을 완료할 수 없습니다.</strong>
          <button
            onClick={() => {
              setFocusPath([...fieldError.path]);
              setEditorDocument((n) => n + 1);
            }}
          >
            {ruleProblem(fieldError)} · 오류 항목으로 이동
          </button>
        </div>
      )}
      {error !== null && !fieldError && (
        <div className={workspace ? "rb-editor-problems" : "section"}>
          {tab === "YAML" &&
          error instanceof ApiError &&
          error.status < 500 &&
          !current ? (
            <RuleProblem error={error} />
          ) : (
            <ErrorBox error={error} />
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
      {rejectedImport && (
        <section
          className="rb-editor-problems"
          role="region"
          aria-label="가져오기 실패"
        >
          <h3>{rejectedImport.name} 가져오기 실패</h3>
          <p>현재 편집 내용이 보존되었습니다.</p>
          <ErrorBox error={rejectedImport.error} />
          {rejectedImport.source !== undefined && (
            <details>
              <summary>가져온 파일 원문</summary>
              <pre>{rejectedImport.source}</pre>
            </details>
          )}
          <button onClick={() => setRejectedImport(null)}>닫기</button>
        </section>
      )}
      {conflict && (
        <section className="rb-editor-problems" aria-label="버전 충돌">
          <h3>다른 창에서 새 버전을 저장했습니다</h3>
          <p>
            최신 버전 {conflict.id.slice(0, 8)}과 내 원문·보호 수순을
            비교하세요. 현재 편집본을 저장하면 해당 버전의 다음 판본이 됩니다.
          </p>
          <details>
            <summary>최신 버전 원문 및 보호 수순</summary>
            <pre>{conflict.source}</pre>
            <pre>{JSON.stringify(conflict.goldens, null, 2)}</pre>
          </details>
          <details>
            <summary>내 원문 및 보호 수순</summary>
            <pre>{displayedSource}</pre>
            <pre>{JSON.stringify(goldens, null, 2)}</pre>
          </details>
          <button
            disabled={!current || busy || !completeGoldens}
            onClick={() => void save(conflict.id)}
          >
            현재 편집본을 최신 버전 다음에 저장
          </button>
          <button onClick={() => setConflict(null)}>계속 편집</button>
        </section>
      )}
    </>
  );
  const analysis = (
    <SemanticPanel
      goldens={goldens}
      revision={revision}
      source={formDirty ? preview : source}
      model={model}
      onJump={jump}
    />
  );
  const authorTools = (
    <>
      {(tab === "폼" || model) && (
        <Rulebook model={tab === "폼" ? form : model!} />
      )}
      <BoardPanel source={source} ready={Boolean(current)} onJump={jump} />
      <GoldenEditor
        rows={goldens}
        model={model}
        disabled={busy || !current}
        onChange={setGoldens}
      />
    </>
  );
  if (workspace) {
    const selected = workspace.selectedPath;
    const activeAction =
      selected?.[0] === "actions" && typeof selected[1] === "number"
        ? model?.actions[selected[1]]
        : undefined;
    const dirty =
      !!hint ||
      formDirty ||
      changedGoldens ||
      source !== (revision?.source ?? "");
    return (
      <>
        <WorkspaceSlot name="files">
          {fileTools}
          {saveButton}
        </WorkspaceSlot>
        <WorkspaceSlot name="explorer">
          <RuleExplorer
            model={model ?? lastValid}
            validation={current ? validated : null}
            selected={selected}
            open={(path, span) => {
              if (!current || busy) return;
              if (tab === "YAML" && span) {
                jump(span.line, span.column, path);
                return;
              }
              setFocusPath(path);
              workspace.selectPath(path);
              workspace.setTab("editor");
              setTab("폼");
            }}
          />
        </WorkspaceSlot>
        <WorkspaceSlot name="validation">
          <span aria-live="polite">
            {hint
              ? "입력 중"
              : checking
                ? "모델 검증 중"
                : current
                  ? "✓ 모델 유효"
                  : error && !(fieldError && typing)
                    ? "⚠ 입력 확인"
                    : "검증 대기"}{" "}
            · {dirty ? "편집본" : revision ? "저장된 판본" : "저장 전"}
          </span>
        </WorkspaceSlot>
        <WorkspaceSlot name="tools">{authorTools}</WorkspaceSlot>
        <SavedGraph
          revision={revision}
          source={model ? source : null}
          jump={jump}
        />
        <header className="rb-editor-top">
          <div>
            <h1>
              {activeAction?.id ?? model?.id ?? lastValid?.id ?? project.name}
            </h1>
            {activeAction?.description ? (
              <p>{activeAction.description}</p>
            ) : null}
          </div>
          {selected && <code>{selected.join(" › ")}</code>}
        </header>
        {problems}
        {editArea}
        {analysis}
      </>
    );
  }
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
              {saveButton}
            </div>
          }
        />
        {editArea}
        {problems}
        {analysis}
        {authorTools}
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
