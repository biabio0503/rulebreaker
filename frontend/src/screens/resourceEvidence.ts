import type { Schemas } from "../api/client";

type Witness = Schemas["SemanticWitness-Output"];
type Warning = Schemas["ResourceWarning"];

function sameMoves(left: Witness, right: Witness) {
  if (!left.moves?.length || left.moves.length !== right.moves?.length)
    return false;
  return left.moves.every((a, index) => {
    const b = right.moves?.[index];
    if (!b || a.actor !== b.actor || a.action !== b.action) return false;
    const params = Object.entries(a.params ?? {});
    return (
      params.length === Object.keys(b.params ?? {}).length &&
      params.every(([name, value]) => b.params?.[name] === value)
    );
  });
}

function corroborates(
  w: Witness,
  resource: Warning,
  relation: Schemas["ResourceRelation"],
) {
  const { field, peer_field, peer_action } = w.observed ?? {};
  const [site] = w.causes ?? [];
  const [candidate] = resource.cause_candidates;
  return (
    w.kind === "transition" &&
    w.basis === "inferred" &&
    w.certainty === "POTENTIAL_RISK" &&
    resource.witness.basis === "inferred" &&
    resource.witness.certainty === "POTENTIAL_RISK" &&
    typeof field === "string" &&
    peer_field === field &&
    typeof peer_action === "string" &&
    relation.anchor_actions.includes(peer_action) &&
    relation.reached_preserving.includes(peer_action) &&
    typeof w.actual === "number" &&
    typeof w.expected === "number" &&
    Object.hasOwn(relation.weights, field) &&
    resource.difference !== 0 &&
    (w.actual - w.expected) * relation.weights[field]! ===
      resource.difference &&
    w.actor === resource.witness.actor &&
    w.trace?.at(-1)?.allowed === true &&
    resource.witness.trace?.at(-1)?.allowed === true &&
    w.causes?.length === 1 &&
    resource.cause_candidates.length === 1 &&
    site?.side === "candidate" &&
    candidate?.side === "candidate" &&
    site.path.length >= 3 &&
    site.path[0] === "actions" &&
    site.path[2] === "effects" &&
    JSON.stringify(site.path) === JSON.stringify(candidate.path) &&
    sameMoves(w, resource.witness)
  );
}

/** Associate an observed discrepancy only when one peer value explains its full weighted residual. */
export function resourceEvidenceLinks(
  report: Schemas["ResourceReport"],
  analysis?: Schemas["SemanticReport"],
) {
  const links = new Map<number, string>();
  if (!analysis?.symmetry || analysis.candidate_hash !== report.candidate_hash)
    return links;
  const candidates = new Set(analysis.symmetry.candidates.map((p) => p.id));
  const peers = (analysis.findings ?? []).filter((w) =>
    candidates.has(w.property_id),
  );
  const used = new Set<string>();
  const ambiguous = new Set<string>();
  report.warnings.forEach((warning, i) => {
    const relation = report.relations[warning.relation];
    if (!relation) return;
    const matches = peers.filter((peer) =>
      corroborates(peer, warning, relation),
    );
    for (const w of matches) {
      if (used.has(w.property_id) || matches.length > 1)
        ambiguous.add(w.property_id);
      used.add(w.property_id);
    }
    if (matches.length === 1) links.set(i, matches[0]!.property_id);
  });
  for (const [index, name] of links)
    if (ambiguous.has(name)) links.delete(index);
  return links;
}
