import { useState } from "react";
import { usePendingInput } from "./formDrafts";
import type { ExpressionDomain, Symbols } from "./RuleExpression";

export type Term =
  | { kind: "literal" | "field"; value: string }
  | { kind: "positive" | "negative"; child: Term }
  | { kind: "add" | "subtract"; left: Term; right: Term };

export type ComparisonChain = {
  kind: "chain";
  domain: string;
  terms: Term[];
  operators: string[];
};
const intDomain: ExpressionDomain = { type: "int" };
const boolDomain: ExpressionDomain = { type: "bool" };

export function domainOf(key: string, symbols: Symbols) {
  return key === "@int"
    ? intDomain
    : key === "@bool"
      ? boolDomain
      : (symbols[key] ?? intDomain);
}
function constant(domain: ExpressionDomain): Term {
  return {
    kind: "literal",
    value:
      domain.type === "int"
        ? "0"
        : domain.type === "bool"
          ? "true"
          : (domain.values?.[0] ?? ""),
  };
}
function termSource(term: Term, domain: ExpressionDomain): string {
  switch (term.kind) {
    case "literal":
      return domain.type === "enum" ? JSON.stringify(term.value) : term.value;
    case "field":
      return term.value;
    case "positive":
      return "(+" + termSource(term.child, domain) + ")";
    case "negative":
      return "(-" + termSource(term.child, domain) + ")";
    default:
      return (
        "(" +
        termSource(term.left, domain) +
        (term.kind === "add" ? " + " : " - ") +
        termSource(term.right, domain) +
        ")"
      );
  }
}
export function validInteger(text: string) {
  return (
    /^[+-]?(0|[1-9][0-9]*)$/.test(text) &&
    Number(text) >= -2147483648 &&
    Number(text) <= 2147483647
  );
}
export function completeTerm(term: Term, domain: ExpressionDomain): boolean {
  switch (term.kind) {
    case "literal":
      return domain.type === "int" ? validInteger(term.value) : !!term.value;
    case "field":
      return !!term.value;
    case "positive":
    case "negative":
      return completeTerm(term.child, domain);
    default:
      return (
        completeTerm(term.left, domain) && completeTerm(term.right, domain)
      );
  }
}
export function sameDomain(a: ExpressionDomain, b: ExpressionDomain) {
  return (
    a.type === b.type &&
    (a.type !== "enum" ||
      JSON.stringify([...(a.values ?? [])].sort()) ===
        JSON.stringify([...(b.values ?? [])].sort()))
  );
}
function TermEditor({
  term,
  domain,
  symbols,
  change,
  name,
}: {
  term: Term;
  domain: ExpressionDomain;
  symbols: Symbols;
  change: (v: Term) => void;
  name: string;
}) {
  const fields = Object.keys(symbols).filter((k) =>
    sameDomain(domain, symbols[k]!),
  );
  return (
    <fieldset className="formula-term">
      <legend>{name}</legend>
      <label>
        항 종류
        <select
          value={term.kind}
          onChange={(e) => {
            const kind = e.target.value;
            if (kind === "field") change({ kind, value: fields[0] ?? "" });
            else if (kind === "positive" || kind === "negative")
              change({ kind, child: term });
            else if (kind === "add" || kind === "subtract")
              change({ kind, left: term, right: constant(domain) });
            else change(constant(domain));
          }}
        >
          <option value="literal">고정값</option>
          <option value="field" disabled={!fields.length}>
            변수
          </option>
          {domain.type === "int" && (
            <>
              <option value="positive">양의 부호 (+)</option>
              <option value="negative">부호 반전 (−)</option>
              <option value="add">덧셈</option>
              <option value="subtract">뺄셈</option>
            </>
          )}
        </select>
      </label>
      {term.kind === "field" && (
        <label>
          참조 변수
          <select
            value={term.value}
            onChange={(e) => change({ ...term, value: e.target.value })}
          >
            {fields.map((f) => (
              <option key={f}>{f}</option>
            ))}
          </select>
        </label>
      )}
      {term.kind === "literal" &&
        (domain.type === "int" ? (
          <label>
            고정 정수
            <input
              type="number"
              step="1"
              value={term.value}
              onChange={(e) => change({ ...term, value: e.target.value })}
            />
          </label>
        ) : (
          <label>
            고정 값
            <select
              value={term.value}
              onChange={(e) => change({ ...term, value: e.target.value })}
            >
              {(domain.type === "bool"
                ? ["true", "false"]
                : (domain.values ?? [])
              ).map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
        ))}
      {(term.kind === "positive" || term.kind === "negative") && (
        <TermEditor
          name="부호를 적용할 항"
          term={term.child}
          domain={domain}
          symbols={symbols}
          change={(child) => change({ ...term, child })}
        />
      )}
      {(term.kind === "add" || term.kind === "subtract") && (
        <>
          <TermEditor
            name="왼쪽 항"
            term={term.left}
            domain={domain}
            symbols={symbols}
            change={(left) => change({ ...term, left })}
          />
          <TermEditor
            name="오른쪽 항"
            term={term.right}
            domain={domain}
            symbols={symbols}
            change={(right) => change({ ...term, right })}
          />
        </>
      )}
    </fieldset>
  );
}
export function ArithmeticEditor({
  label,
  symbols,
  initial,
  apply,
}: {
  label: string;
  symbols: Symbols;
  initial?: Term;
  apply: (v: string) => void;
}) {
  const [term, setTerm] = useState<Term>(() => initial ?? constant(intDomain));
  const text = termSource(term, intDomain);
  const [changed, setChanged] = useState(false);
  usePendingInput(
    changed
      ? `${label} 조합에서 ‘수식 값 사용’을 누르거나 조합을 닫아 주세요.`
      : null,
  );
  return (
    <>
      <TermEditor
        name="결과 수식"
        term={term}
        symbols={symbols}
        domain={intDomain}
        change={(next) => {
          setTerm(next);
          setChanged(true);
        }}
      />
      <code>{text}</code>
      <button
        disabled={
          !changed || !completeTerm(term, intDomain) || text.length > 1024
        }
        onClick={() => {
          apply(text);
          setChanged(false);
        }}
      >
        수식 값 사용
      </button>
    </>
  );
}
export function newChain(
  domain = "@int",
  symbols: Symbols = {},
): ComparisonChain {
  const type = domainOf(domain, symbols);
  return {
    kind: "chain",
    domain,
    terms: [constant(type), constant(type)],
    operators: ["=="],
  };
}
export function chainSource(spec: ComparisonChain, symbols: Symbols) {
  const domain = domainOf(spec.domain, symbols);
  return spec.terms
    .map(
      (term, i) =>
        (i ? " " + spec.operators[i - 1] + " " : "") + termSource(term, domain),
    )
    .join("");
}
export function ChainEditor({
  spec,
  symbols,
  change,
}: {
  spec: ComparisonChain;
  symbols: Symbols;
  change: (v: ComparisonChain) => void;
}) {
  const domain = domainOf(spec.domain, symbols);
  const ops =
    domain.type === "int" ? ["==", "!=", "<", "<=", ">", ">="] : ["==", "!="];
  return (
    <>
      <label>
        비교할 자료형
        <select
          value={spec.domain}
          onChange={(e) => change(newChain(e.target.value, symbols))}
        >
          <option value="@int">정수</option>
          <option value="@bool">불리언</option>
          {Object.entries(symbols)
            .filter(([, d]) => d.type === "enum")
            .map(([key]) => (
              <option key={key} value={key}>
                {key}의 열거 값
              </option>
            ))}
        </select>
      </label>
      {spec.terms.map((term, i) => (
        <div key={i}>
          {i > 0 && (
            <label>
              비교 연산자 {i}
              <select
                value={spec.operators[i - 1]}
                onChange={(e) =>
                  change({
                    ...spec,
                    operators: spec.operators.map((k, j) =>
                      i - 1 === j ? e.target.value : k,
                    ),
                  })
                }
              >
                {ops.map((op) => (
                  <option key={op}>{op}</option>
                ))}
              </select>
            </label>
          )}
          <TermEditor
            name={"비교 항 " + (i + 1)}
            term={term}
            symbols={symbols}
            domain={domain}
            change={(next) =>
              change({
                ...spec,
                terms: spec.terms.map((old, j) => (i === j ? next : old)),
              })
            }
          />
        </div>
      ))}
      <button
        onClick={() =>
          change({
            ...spec,
            terms: [...spec.terms, constant(domain)],
            operators: [...spec.operators, "=="],
          })
        }
      >
        비교 항 추가
      </button>
      <button
        disabled={spec.terms.length <= 2}
        onClick={() =>
          change({
            ...spec,
            terms: spec.terms.slice(0, -1),
            operators: spec.operators.slice(0, -1),
          })
        }
      >
        마지막 비교 항 제거
      </button>
    </>
  );
}
