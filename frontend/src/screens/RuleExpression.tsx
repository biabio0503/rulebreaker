import { useEffect, useState } from "react";
import { one } from "../api/client";
import { usePendingInput } from "./formDrafts";
import {
  clauseFromTree,
  termFromTree,
  type Tree,
  type Clause,
} from "./ExpressionTree";
import type { RuleModel, Schemas } from "../api/client";

import {
  ArithmeticEditor,
  ChainEditor,
  chainSource,
  completeTerm,
  domainOf,
  validInteger,
  newChain,
  sameDomain,
} from "./FormulaTerms";
type Scalar = string | number | boolean;
export type ExpressionDomain = {
  type: "int" | "bool" | "enum";
  values?: string[];
};
export type Symbols = Record<string, ExpressionDomain>;

export function expressionSymbols(
  model: RuleModel,
  params: Schemas["Action"]["params"] = {},
): Symbols {
  return Object.fromEntries([
    ["active_player", { type: "enum", values: model.actors }],
    ["reward", { type: "int" }],
    ...Object.keys(model.contribution).map((key) => [key, { type: "int" }]),
    ...Object.entries(model.state),
    ...Object.entries(params ?? {}),
  ]);
}

function makeLeaf(
  symbols: Symbols,
  left = Object.keys(symbols)[0] ?? "",
): Clause {
  const domain = symbols[left];
  return {
    kind: "comparison",
    left,
    operator: "==",
    operand:
      domain?.type === "enum"
        ? (domain.values?.[0] ?? "")
        : domain?.type === "int"
          ? "0"
          : "true",
    variable: false,
  };
}
function clauseSource(node: Clause, symbols: Symbols): string {
  if (node.kind === "retained") return node.source;
  if (node.kind === "boolean") return node.value;
  if (node.kind === "chain") return chainSource(node, symbols);
  if (node.kind === "not") return `not (${clauseSource(node.child, symbols)})`;
  if (node.kind === "comparison") {
    const operand =
      !node.variable && symbols[node.left]?.type === "enum"
        ? JSON.stringify(node.operand)
        : node.operand;
    return `${node.left} ${node.operator} ${operand}`;
  }
  return node.children
    .map((child) => `(${clauseSource(child, symbols)})`)
    .join(` ${node.kind} `);
}

function completeClause(node: Clause, symbols: Symbols): boolean {
  switch (node.kind) {
    case "comparison":
      return node.variable || symbols[node.left]?.type !== "int"
        ? !!node.operand
        : validInteger(node.operand);
    case "not":
      return completeClause(node.child, symbols);
    case "chain":
      return node.terms.every((term) =>
        completeTerm(term, domainOf(node.domain, symbols)),
      );
    case "and":
    case "or":
      return node.children.every((child) => completeClause(child, symbols));
    default:
      return true;
  }
}

function ClauseEditor({
  node,
  symbols,
  change,
}: {
  node: Clause;
  symbols: Symbols;
  change: (v: Clause) => void;
}) {
  const domain = node.kind === "comparison" ? symbols[node.left] : undefined;
  const variables = Object.keys(symbols);
  const peers = variables.filter(
    (k) => domain && sameDomain(domain, symbols[k]!),
  );
  return (
    <div className="condition-node">
      <label>
        조건 구조
        <select
          value={node.kind}
          onChange={(e) => {
            const kind = e.target.value;
            if (kind === "boolean") change({ kind, value: "true" });
            else if (kind === "chain") change(newChain());
            else if (kind === "not") change({ kind, child: node });
            else if (kind === "and" || kind === "or")
              change({
                kind,
                children:
                  node.kind === "and" || node.kind === "or"
                    ? node.children
                    : [node, makeLeaf(symbols)],
              });
            else change(makeLeaf(symbols));
          }}
        >
          <option value="comparison">변수 비교</option>
          <option value="boolean">참·거짓 값</option>
          {node.kind === "retained" && (
            <option value="retained">기존 하위 수식</option>
          )}
          <option value="chain">수식·연쇄 비교</option>
          <option value="and">모두 만족 (AND)</option>
          <option value="or">하나 이상 만족 (OR)</option>
          <option value="not">부정 (NOT)</option>
        </select>
      </label>
      {node.kind === "retained" && (
        <div>
          <code>{node.source}</code>
          <p>이 하위식은 원문 입력란이나 YAML에서 편집할 수 있습니다.</p>
        </div>
      )}
      {node.kind === "boolean" && (
        <div className="form-row">
          <label>
            불리언 값
            <select
              value={node.value}
              onChange={(e) =>
                change({ kind: "boolean", value: e.target.value })
              }
            >
              {[
                "true",
                "false",
                ...variables.filter((k) => symbols[k]?.type === "bool"),
              ].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label>
            왼쪽 변수
            <select
              value=""
              onChange={(e) => change(makeLeaf(symbols, e.target.value))}
            >
              <option value="">변수 비교로 바꾸기</option>
              {variables.map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </label>
        </div>
      )}
      {node.kind === "chain" && (
        <ChainEditor spec={node} symbols={symbols} change={change} />
      )}
      {node.kind === "comparison" && (
        <div className="form-row">
          <label>
            왼쪽 변수
            <select
              value={node.left}
              onChange={(e) => change(makeLeaf(symbols, e.target.value))}
            >
              {variables.map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </label>
          <label>
            비교
            <select
              value={node.operator}
              onChange={(e) => change({ ...node, operator: e.target.value })}
            >
              {(domain?.type === "int"
                ? ["==", "!=", "<", "<=", ">", ">="]
                : ["==", "!="]
              ).map((op) => (
                <option key={op}>{op}</option>
              ))}
            </select>
          </label>
          <label>
            비교 대상
            <select
              value={node.variable ? "variable" : "literal"}
              onChange={(e) => {
                if (e.target.value === "variable")
                  change({
                    ...node,
                    variable: true,
                    operand: peers[0] ?? node.left,
                  });
                else {
                  const leaf = makeLeaf(symbols, node.left);
                  if (leaf.kind === "comparison")
                    change({ ...leaf, operator: node.operator });
                }
              }}
            >
              <option value="literal">고정값</option>
              <option value="variable">다른 변수</option>
            </select>
          </label>
          <label>
            오른쪽 값
            {node.variable || domain?.type !== "int" ? (
              <select
                value={node.operand}
                onChange={(e) => change({ ...node, operand: e.target.value })}
              >
                {(node.variable
                  ? peers
                  : domain?.type === "enum"
                    ? (domain.values ?? [])
                    : ["true", "false"]
                ).map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            ) : (
              <input
                type="number"
                step="1"
                value={node.operand}
                onChange={(e) => change({ ...node, operand: e.target.value })}
              />
            )}
          </label>
        </div>
      )}
      {node.kind === "not" && (
        <ClauseEditor
          node={node.child}
          symbols={symbols}
          change={(child) => change({ ...node, child })}
        />
      )}
      {(node.kind === "and" || node.kind === "or") && (
        <>
          {node.children.map((child, i) => (
            <div key={i}>
              <ClauseEditor
                node={child}
                symbols={symbols}
                change={(v) =>
                  change({
                    ...node,
                    children: node.children.map((n, j) => (i === j ? v : n)),
                  })
                }
              />
              {node.children.length > 2 && (
                <button
                  onClick={() =>
                    change({
                      ...node,
                      children: node.children.filter((_, j) => j !== i),
                    })
                  }
                >
                  하위 조건 제거
                </button>
              )}
            </div>
          ))}
          <button
            onClick={() =>
              change({
                ...node,
                children: [...node.children, makeLeaf(symbols)],
              })
            }
          >
            하위 조건 추가
          </button>
        </>
      )}
    </div>
  );
}

function ConditionBuilder({
  label,
  initial,
  symbols,
  onChange,
}: {
  label: string;
  symbols: Symbols;
  onChange: (v: Scalar) => void;
  initial?: Tree;
}) {
  const [node, setNode] = useState(() =>
    initial ? clauseFromTree(initial, symbols) : makeLeaf(symbols),
  );
  const source = clauseSource(node, symbols);
  const [changed, setChanged] = useState(false);
  usePendingInput(
    changed
      ? `${label} 조합에서 ‘조건 사용’을 누르거나 조합을 닫아 주세요.`
      : null,
  );
  return (
    <>
      <ClauseEditor
        node={node}
        symbols={symbols}
        change={(next) => {
          setNode(next);
          setChanged(true);
        }}
      />
      <code>{source}</code>
      <button
        disabled={
          !changed || !completeClause(node, symbols) || source.length > 1024
        }
        onClick={() => {
          onChange(source);
          setChanged(false);
        }}
      >
        조건 사용
      </button>
    </>
  );
}
function ValueBuilder({
  label,
  initial,
  domain,
  symbols,
  onChange,
}: {
  label: string;
  domain: ExpressionDomain;
  symbols: Symbols;
  initial?: Tree;
  onChange: (v: Scalar) => void;
}) {
  const peers = Object.keys(symbols).filter((k) =>
    sameDomain(domain, symbols[k]!),
  );
  const compact =
    initial &&
    (initial.op === "add" || initial.op === "sub") &&
    initial.children[0]?.op === "name" &&
    initial.children[1]?.op === "literal";
  const [variable, setVariable] = useState(
    initial?.op === "name"
      ? String(initial.value)
      : compact
        ? String(initial.children[0]!.value)
        : "",
  );
  const [op, setOp] = useState(
    compact ? (initial.op === "add" ? "+" : "-") : "",
  );
  const [operand, setOperand] = useState(
    compact ? String(initial.children[1]!.value) : "0",
  );
  const [literal, setLiteral] = useState(
    initial?.op === "literal"
      ? String(initial.value)
      : domain.type === "enum"
        ? (domain.values?.[0] ?? "")
        : domain.type === "bool"
          ? "true"
          : "0",
  );
  const [changed, setChanged] = useState(false);
  usePendingInput(
    changed
      ? `${label} 조합에서 ‘값 사용’을 누르거나 조합을 닫아 주세요.`
      : null,
  );
  let computed: Scalar = literal;
  if (variable) computed = op ? `${variable} ${op} ${operand}` : variable;
  else if (domain.type === "enum") computed = JSON.stringify(literal);
  else if (domain.type === "bool") computed = literal === "true";
  else if (literal !== "") computed = Number(literal);
  return (
    <>
      <div className="form-row" onChange={() => setChanged(true)}>
        <label>
          기준 변수
          <select
            value={variable}
            onChange={(e) => setVariable(e.target.value)}
          >
            <option value="">고정값</option>
            {peers.map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
        {domain.type === "int" ? (
          <>
            {variable && (
              <label>
                계산
                <select value={op} onChange={(e) => setOp(e.target.value)}>
                  <option value="">그대로</option>
                  <option value="+">더하기</option>
                  <option value="-">빼기</option>
                </select>
              </label>
            )}
            {(!variable || op) && (
              <label>
                정수
                <input
                  type="number"
                  step="1"
                  value={variable ? operand : literal}
                  onChange={(e) =>
                    variable
                      ? setOperand(e.target.value)
                      : setLiteral(e.target.value)
                  }
                />
              </label>
            )}
          </>
        ) : (
          !variable && (
            <label>
              설정할 값
              <select
                value={literal}
                onChange={(e) => setLiteral(e.target.value)}
              >
                {(domain.type === "enum"
                  ? (domain.values ?? [])
                  : ["true", "false"]
                ).map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
          )
        )}
      </div>
      <code>{String(computed)}</code>
      <button
        disabled={
          (!changed && !!initial) ||
          (!variable && literal === "") ||
          (domain.type === "int" &&
            (!variable
              ? !validInteger(literal)
              : !!op && !validInteger(operand)))
        }
        onClick={() => {
          onChange(computed);
          setChanged(false);
        }}
      >
        값 사용
      </button>
      {domain.type === "int" && (
        <details>
          <summary>복합 산술식</summary>
          <ArithmeticEditor
            label={label}
            initial={initial && termFromTree(initial)}
            symbols={symbols}
            apply={onChange}
          />
        </details>
      )}
      {domain.type === "bool" && (
        <details>
          <summary>조건 결과 대입</summary>
          <ConditionBuilder
            label={label}
            initial={initial}
            symbols={symbols}
            onChange={onChange}
          />
        </details>
      )}
    </>
  );
}

function ExistingExpression({
  label,
  request,
  value,
  domain,
  symbols,
  onChange,
}: {
  label: string;
  request: string;
  value: Scalar;
  domain?: ExpressionDomain;
  symbols: Symbols;
  onChange: (value: Scalar) => void;
}) {
  const expected = domain ?? { type: "bool" as const };
  const [tree, setTree] = useState<Tree>();
  const [error, setError] = useState(false);
  const [replace, setReplace] = useState(false);
  useEffect(() => {
    const ctl = new AbortController();
    if (typeof value !== "string" || !value.trim()) return;
    one("ExprNode", "/expressions/parse", JSON.parse(request), ctl.signal)
      .then(setTree)
      .catch(() => {
        if (!ctl.signal.aborted) setError(true);
      });
    return () => ctl.abort();
  }, [request, value]);
  const initial: Tree | undefined =
    typeof value === "string"
      ? tree
      : { op: "literal", type: expected.type, children: [], value };
  if (!initial && !replace && typeof value === "string" && value.trim()) {
    if (error)
      return (
        <div>
          <p>현재 수식은 원문 입력란이나 YAML에서 확인하고 편집하세요.</p>
          <button onClick={() => setReplace(true)}>새 조합 작성</button>
        </div>
      );
    return <p role="status">기존 수식을 읽는 중…</p>;
  }
  return domain ? (
    <ValueBuilder
      label={label}
      initial={initial}
      domain={domain}
      symbols={symbols}
      onChange={onChange}
    />
  ) : (
    <ConditionBuilder
      label={label}
      initial={initial}
      symbols={symbols}
      onChange={onChange}
    />
  );
}

export default function RuleExpression({
  label,
  value,
  symbols,
  domain,
  onChange,
}: {
  label: string;
  value: Scalar;
  symbols: Symbols;
  domain?: ExpressionDomain;
  onChange: (v: Scalar) => void;
}) {
  const [open, setOpen] = useState(false);
  // A validation response can add default fields or reorder model keys. Keep an
  // open draft mounted when its expression and available types are identical.
  const request = open
    ? JSON.stringify({
        expression: value,
        expected: { type: domain?.type ?? "bool", values: domain?.values },
        symbols: Object.fromEntries(
          Object.keys(symbols)
            .sort()
            .map((name) => [
              name,
              { type: symbols[name]!.type, values: symbols[name]!.values },
            ]),
        ),
      })
    : "";

  return (
    <div className="expression-field">
      <label className="field">
        <span>{label}</span>
        <input
          value={String(value)}
          onChange={(e) => onChange(e.target.value)}
        />
      </label>
      <details onToggle={(e) => setOpen(e.currentTarget.open)}>
        <summary>{label} 조합</summary>
        {open && (
          <ExistingExpression
            key={request}
            label={label}
            request={request}
            value={value}
            domain={domain}
            symbols={symbols}
            onChange={onChange}
          />
        )}
      </details>
    </div>
  );
}
