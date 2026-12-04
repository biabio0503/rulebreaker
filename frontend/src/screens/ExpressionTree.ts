import type { Schemas } from "../api/client";
import type { ComparisonChain, Term } from "./FormulaTerms";
import type { Symbols } from "./RuleExpression";

export type Tree = Schemas["ExprNode"];
export type Clause =
  | {
      kind: "comparison";
      left: string;
      operator: string;
      operand: string;
      variable: boolean;
    }
  | { kind: "and" | "or"; children: Clause[] }
  | ComparisonChain
  | { kind: "not"; child: Clause }
  | { kind: "boolean"; value: string }
  | { kind: "retained"; source: string };

const operators = {
  eq: "==",
  ne: "!=",
  gt: ">",
  lt: "<",
  ge: ">=",
  le: "<=",
  add: "+",
  sub: "-",
  and: "and",
  or: "or",
} as const;
function source(node: Tree): string {
  if (node.op === "name") return String(node.value);
  if (node.op === "literal") return JSON.stringify(node.value);
  if (node.op === "not" || node.op === "neg") {
    return (
      "(" + (node.op === "not" ? "not " : "-") + source(node.children[0]!) + ")"
    );
  }
  return (
    "(" + node.children.map(source).join(" " + operators[node.op] + " ") + ")"
  );
}

export function termFromTree(node: Tree): Term | undefined {
  if (node.op === "name" || node.op === "literal")
    return {
      kind: node.op === "name" ? "field" : "literal",
      value: String(node.value),
    };
  const left = node.children[0] && termFromTree(node.children[0]);
  if (!left) return;
  if (node.op === "neg") return { kind: "negative", child: left };
  if (node.op === "add" || node.op === "sub") {
    const right = termFromTree(node.children[1]!);
    if (right)
      return { kind: node.op === "add" ? "add" : "subtract", left, right };
  }
}

export function clauseFromTree(node: Tree, symbols: Symbols): Clause {
  if (node.op === "not")
    return { kind: "not", child: clauseFromTree(node.children[0]!, symbols) };
  if (node.op === "and" || node.op === "or")
    return {
      kind: node.op,
      children: node.children.map((child) => clauseFromTree(child, symbols)),
    };
  if (node.op === "name" || node.op === "literal")
    return { kind: "boolean", value: String(node.value) };
  const [left, right] = node.children;
  if (
    left &&
    right &&
    node.op !== "add" &&
    node.op !== "sub" &&
    node.op !== "neg"
  ) {
    const operator = operators[node.op];
    if (left.op === "name" && (right.op === "name" || right.op === "literal"))
      return {
        kind: "comparison",
        left: String(left.value),
        operator,
        operand: String(right.value),
        variable: right.op === "name",
      };
    const first = termFromTree(left),
      second = termFromTree(right);
    const domain =
      left.type === "enum"
        ? [left, right].find((n) => n.op === "name")?.value
        : "@" + left.type;
    if (
      first &&
      second &&
      typeof domain === "string" &&
      (domain.startsWith("@") || Object.hasOwn(symbols, domain))
    ) {
      return {
        kind: "chain",
        domain,
        terms: [first, second],
        operators: [operator],
      };
    }
  }
  // Comparisons between Boolean formulas are executable but have no term control.
  // Keep their subtree intact if an enclosing AND/OR sibling is edited.
  return { kind: "retained", source: source(node) };
}
