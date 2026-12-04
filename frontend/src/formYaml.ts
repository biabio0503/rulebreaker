import {
  isMap,
  isNode,
  isScalar,
  isSeq,
  parseDocument,
  stringify,
  type Document,
  type Node,
  type ScalarTag,
  type SchemaOptions,
} from "yaml";

export type ItemPath = [...(string | number)[], number];

function record(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function equal(a: unknown, b: unknown) {
  return a === b || JSON.stringify(a) === JSON.stringify(b);
}

// A single value edit need not reflow surrounding collections or touch their comments.
function changedScalar(
  before: unknown,
  after: unknown,
  path: (string | number)[] = [],
):
  | { path: (string | number)[]; value: string | boolean | number | null }
  | undefined {
  if (equal(before, after)) return;
  if (
    Array.isArray(before) &&
    Array.isArray(after) &&
    before.length === after.length
  ) {
    const changes = after
      .map((v, i) => (equal(before[i], v) ? -1 : i))
      .filter((i) => i >= 0);
    if (changes.length === 1) {
      const i = changes[0]!;
      return changedScalar(before[i], after[i], [...path, i]);
    }
  } else if (record(before) && record(after)) {
    const keys = Object.keys(after);
    if (
      keys.length !== Object.keys(before).length ||
      keys.some((k) => !Object.hasOwn(before, k))
    )
      return;
    const changes = keys.filter((k) => !equal(before[k], after[k]));
    if (changes.length === 1) {
      const key = changes[0]!;
      return changedScalar(before[key], after[key], [...path, key]);
    }
  } else if (
    !record(before) &&
    !Array.isArray(before) &&
    (after === null ||
      typeof after === "string" ||
      typeof after === "boolean" ||
      (typeof after === "number" && Number.isFinite(after)))
  ) {
    return { path, value: after };
  }
}

function needsEscape(character: string) {
  const code = character.charCodeAt(0);
  return (code >= 0x7f && code <= 0x9f) || code === 0xfffe || code === 0xffff;
}

function quoted(value: string) {
  return Array.from(JSON.stringify(value), (ch) =>
    needsEscape(ch)
      ? "\\u" + ch.charCodeAt(0).toString(16).padStart(4, "0")
      : ch,
  ).join("");
}

// Match the local compiler when JavaScript's YAML 1.1 emitter would produce a
// plain merge/value token, a numeric spelling or an unescaped line break.
const compatibleStrings: SchemaOptions["customTags"] = (tags) =>
  tags
    .filter(
      (tag) => typeof tag === "string" || tag.tag !== "tag:yaml.org,2002:merge",
    )
    .map((tag) => {
      if (
        typeof tag === "string" ||
        tag.tag !== "tag:yaml.org,2002:str" ||
        !tag.stringify
      )
        return tag;
      const stringifyString = tag.stringify;
      const compatible: ScalarTag = {
        ...tag,
        stringify(node, ctx, onComment, onChompKeep) {
          const value = node.value;
          if (
            typeof value === "string" &&
            (value === "<<" ||
              value === "=" ||
              /^[+\-.\d]/.test(value) ||
              Array.from(value).some(needsEscape))
          )
            return quoted(value);
          return stringifyString(node, ctx, onComment, onChompKeep);
        },
      };
      return compatible;
    });

function scalarSource(value: string | number | boolean | null) {
  if (typeof value !== "string") return String(value);
  if (
    /^[a-z_][a-z0-9_-]*$/i.test(value) &&
    !/^(?:y|n|yes|no|true|false|on|off|null)$/i.test(value)
  )
    return value;
  return quoted(value);
}

// Keep comments attached to surviving list entries, including moves and deletions.
function sequenceOrigins(before: unknown[], after: unknown[]) {
  const used = new Set<number>();
  const matches = after.map((value) => {
    const index = before.findIndex(
      (old, i) => !used.has(i) && equal(value, old),
    );
    if (index >= 0) used.add(index);
    return index;
  });
  for (const [i, value] of after.entries()) {
    if (matches[i] !== -1 || !record(value) || typeof value.id !== "string")
      continue;
    const index = before.findIndex(
      (old, j) => !used.has(j) && record(old) && old.id === value.id,
    );
    if (index >= 0) {
      matches[i] = index;
      used.add(index);
    }
  }
  return matches.map((match, i) =>
    match < 0 && before.length === after.length && !used.has(i) ? i : match,
  );
}

function merge(
  context: { doc: Document; list?: unknown; removed?: number },
  node: Node | undefined,
  before: unknown,
  after: unknown,
): Node {
  const { doc } = context;
  if (isMap(node) && record(after)) {
    const previous = record(before) ? before : {};
    for (const pair of [...node.items]) {
      if (!isScalar(pair.key) || typeof pair.key.value !== "string")
        throw new Error("문자열 키만 폼으로 편집할 수 있습니다.");
      const key = pair.key.value;
      if (Object.hasOwn(after, key)) {
        pair.value = merge(
          context,
          isNode(pair.value) ? pair.value : undefined,
          previous[key],
          after[key],
        );
      } else if (Object.hasOwn(previous, key)) {
        node.delete(key);
      } else if (isScalar(pair.value)) {
        // Optional nulls are sometimes omitted from the compiler's public AST.
        pair.value.value = null;
      }
    }
    for (const [key, value] of Object.entries(after)) {
      if (!node.has(key) && !equal(previous[key], value))
        node.add(doc.createPair(key, value));
    }
    return node;
  }
  if (isSeq(node) && Array.isArray(after) && Array.isArray(before)) {
    const original = node.items.slice();
    const origins =
      node === context.list && context.removed !== undefined
        ? after.map((_, i) => (i < context.removed! ? i : i + 1))
        : sequenceOrigins(before, after);
    node.items = after.map((value, i) => {
      const index = origins[i]!;
      const entry = original[index];
      return merge(
        context,
        isNode(entry) ? entry : undefined,
        before[index],
        value,
      );
    });
    return node;
  }
  if (isScalar(node) && !record(after) && !Array.isArray(after)) {
    node.value = after;
    return node;
  }
  const replacement = doc.createNode(after);
  if (node) {
    replacement.comment = node.comment;
    replacement.commentBefore = node.commentBefore;
    replacement.spaceBefore = node.spaceBefore;
  }
  return replacement;
}

/** Edit the original YAML tree using the compiler's typed values, including omitted defaults. */
export function formYaml(
  source: string,
  before: unknown,
  after: unknown,
  removed?: ItemPath,
): string {
  const options = {
    version: "1.1",
    customTags: compatibleStrings,
    aliasDuplicateObjects: false,
    lineWidth: 0,
  } as const;
  if (!source || !before) return stringify(after, options);
  if (equal(before, after)) return source;
  // Resolve scalar types from the validated model. JS and PyYAML disagree on e.g. plain y/n.
  const doc: Document = parseDocument(source, {
    schema: "failsafe",
    resolveKnownTags: false,
  });
  if (doc.errors.length)
    throw new Error("원문 형식을 보존하려면 이 문서는 YAML에서 편집하세요.");
  const change = !removed && changedScalar(before, after);
  if (change) {
    const node = doc.getIn(change.path, true);
    if (isScalar(node) && node.range && !node.type?.startsWith("BLOCK_")) {
      const [start, end] = node.range;
      // Empty implicit nulls may begin at a separator, where insertion also needs whitespace.
      if (start < end)
        return (
          source.slice(0, start) +
          scalarSource(change.value) +
          source.slice(end)
        );
    }
  }
  doc.setSchema("1.1", { customTags: compatibleStrings });
  const context = {
    doc,
    list: removed && doc.getIn(removed.slice(0, -1), true),
    removed: removed?.at(-1) as number | undefined,
  };
  doc.contents = merge(context, doc.contents ?? undefined, before, after);
  return doc.toString({ lineWidth: 0 });
}
