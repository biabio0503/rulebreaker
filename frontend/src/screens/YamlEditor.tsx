import { useId, useLayoutEffect, useMemo, useRef, type RefObject } from "react";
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
}: {
  source: string;
  readOnly: boolean;
  invalid: boolean;
  editor: RefObject<HTMLTextAreaElement | null>;
  onChange: (s: string) => void;
}) {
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
  const text = useMemo(() => highlighted(source), [source]);
  const numbers = useMemo(
    () =>
      source
        .split(/\r\n|[\r\n\u0085\u2028\u2029]/)
        .map((_, i) => String(i + 1))
        .join("\n"),
    [source],
  );
  return (
    <>
      <div className="code-edit">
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
