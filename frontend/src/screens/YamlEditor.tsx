import {
  useId,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type RefObject,
} from "react";
import EditorModule from "react-simple-code-editor";
import { CST, Lexer } from "yaml";
import example from "./take-example.yaml?raw";

// The published CommonJS entry exposes its React component under exports.default.
const Editor =
  (EditorModule as { default?: typeof EditorModule }).default ?? EditorModule;

function highlighted(source: string) {
  if (source.length > 256 * 1024) return source;
  const pieces: { text: string; kind: string }[] = [];
  let scalar = false,
    length = 0;
  for (const token of new Lexer().lex(source)) {
    if (!scalar && token === CST.SCALAR) {
      scalar = true;
      continue;
    }
    if (!scalar && (token === CST.FLOW_END || token === CST.DOCUMENT)) continue;
    let kind = scalar ? "scalar" : (CST.tokenType(token) ?? "plain");
    scalar = false;
    if (kind === "map-value-ind") {
      let i = pieces.length - 1;
      while (i >= 0 && pieces[i]?.kind === "space") i--;
      if (
        i >= 0 &&
        ["scalar", "double-quoted-scalar", "single-quoted-scalar"].includes(
          pieces[i]!.kind,
        )
      )
        pieces[i]!.kind = "key";
    }
    if (kind === "scalar" && /^(true|false|null|-?\d+)$/i.test(token))
      kind = "literal";
    pieces.push({ text: token, kind });
    length += token.length;
    if (pieces.length > 16000) return source;
  }
  if (length !== source.length) return source;
  return pieces.map((p, i) => (
    <span key={i} className={"yaml-" + p.kind}>
      {p.text}
    </span>
  ));
}

export default function YamlEditor({
  source,
  readOnly,
  invalid,
  editor,
  onChange,
  searchable = false,
  selectedLine,
}: {
  source: string;
  readOnly: boolean;
  searchable?: boolean;
  selectedLine?: number;
  invalid: boolean;
  editor: RefObject<HTMLTextAreaElement | null>;
  onChange: (s: string) => void;
}) {
  const [searching, setSearching] = useState(false);
  const [query, setQuery] = useState("");
  const search = useRef<HTMLInputElement>(null);
  const canFind = query.length > 0 && source.includes(query);
  function findNext() {
    const input = editor.current;
    if (!input || !canFind) return;
    const start = source.indexOf(query, input.selectionEnd);
    const offset = start < 0 ? source.indexOf(query) : start;
    input.focus();
    input.setSelectionRange(offset, offset + query.length);
    const line = source
      .slice(0, offset)
      .split(/\r\n|[\r\n\u0085\u2028\u2029]/).length;
    input.scrollTop = Math.max(0, (line - 3) * 22);
  }
  const gutter = useRef<HTMLPreElement>(null);
  const stack = useRef<HTMLDivElement>(null);
  const textareaId = useId();
  useLayoutEffect(() => {
    const input = stack.current?.querySelector("textarea") ?? null;
    editor.current = input;
    if (input) {
      input.setAttribute("aria-invalid", String(invalid));
      input.wrap = "off";
    }
    return () => {
      editor.current = null;
    };
  }, [invalid, editor]);
  useLayoutEffect(() => {
    const input = editor.current;
    if (!input || !selectedLine) return;
    const rowTop = 12 + (selectedLine - 1) * 22;
    if (
      rowTop < input.scrollTop ||
      rowTop + 22 > input.scrollTop + input.clientHeight
    ) {
      input.scrollTop = Math.max(0, rowTop - 44);
      if (gutter.current) gutter.current.scrollTop = input.scrollTop;
      const layer = stack.current?.querySelector("pre");
      if (layer) layer.scrollTop = input.scrollTop;
    }
  }, [editor, selectedLine]);
  const text = useMemo(() => highlighted(source), [source]);
  const numbers = useMemo(() => {
    const lines = source
      .split(/\r\n|[\r\n\u0085\u2028\u2029]/)
      .map((_, i) => String(i + 1));
    if (!selectedLine || selectedLine > lines.length) return lines.join("\n");
    return (
      <>
        {lines
          .slice(0, selectedLine - 1)
          .map((n) => n + "\n")
          .join("")}
        <mark title="선택된 규칙 위치">{selectedLine}</mark>
        {selectedLine < lines.length
          ? "\n" + lines.slice(selectedLine).join("\n")
          : ""}
      </>
    );
  }, [source, selectedLine]);
  return (
    <>
      {searchable && (
        <div className="rb-source-search">
          <button
            aria-expanded={searching}
            onClick={() => {
              setSearching(!searching);
              if (!searching)
                requestAnimationFrame(() => search.current?.focus());
            }}
          >
            원문 검색
          </button>
          {searching && (
            <>
              <input
                ref={search}
                type="search"
                aria-label="원문 검색어"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    event.preventDefault();
                    findNext();
                  }
                  if (event.key === "Escape") {
                    setSearching(false);
                    editor.current?.focus();
                  }
                }}
              />
              <button disabled={!canFind} onClick={findNext}>
                다음 일치 항목
              </button>
              {query && !canFind && (
                <small role="status">일치하는 문자열 없음</small>
              )}
            </>
          )}
        </div>
      )}
      <div
        className="code-edit"
        onKeyDown={(event) => {
          if (
            searchable &&
            (event.ctrlKey || event.metaKey) &&
            event.key === "f"
          ) {
            event.preventDefault();
            setSearching(true);
            requestAnimationFrame(() => {
              search.current?.focus();
              search.current?.select();
            });
          }
        }}
      >
        <pre className="gutter" ref={gutter} aria-hidden="true">
          {numbers}
        </pre>
        <div
          className="source-stack"
          ref={stack}
          onScrollCapture={(e) => {
            if (!(e.target instanceof HTMLTextAreaElement)) return;
            const layer = stack.current?.querySelector("pre");
            if (gutter.current) gutter.current.scrollTop = e.target.scrollTop;
            if (layer) {
              layer.scrollTop = e.target.scrollTop;
              layer.scrollLeft = e.target.scrollLeft;
            }
          }}
        >
          <label className="sr-only" htmlFor={textareaId}>
            YAML 소스
          </label>
          <Editor
            textareaId={textareaId}
            value={source}
            disabled={readOnly}
            onValueChange={onChange}
            highlight={() => (
              <>
                {text}
                {"\n"}
              </>
            )}
            padding={{ top: 12, bottom: 12, left: 10, right: 10 }}
            tabSize={2}
            preClassName="syntax-layer"
            style={{ height: "100%", font: "12px/22px var(--mono)" }}
          />
        </div>
      </div>
      <details className="form-preview">
        <summary>DSL 작성 예제</summary>
        <p>
          공유 상태에 남은 돌 수를 기록합니다. 각 참여자는 한 행동으로 돌을 한두
          개 가져가고, 마지막 돌이 사라지면 게임이 끝납니다.
        </p>
        <pre aria-label="DSL 예제 코드">{example}</pre>
      </details>
    </>
  );
}
