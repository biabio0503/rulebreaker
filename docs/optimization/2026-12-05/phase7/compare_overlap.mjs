import { readFileSync, writeFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { resourceEvidenceLinks } from "../../../../frontend/src/screens/resourceEvidence.ts";

function raw(name) {
  return JSON.parse(gunzipSync(readFileSync(new URL("./" + name + "/raw.json.gz", import.meta.url))));
}

const summary = {};
for (const split of ["dev", "validation", "public-dev"]) {
  const peers = new Map(raw("overlap-" + split).map((row) => [row.id, row.product]));
  const rows = [];
  for (const {id, product} of raw("resource-" + split)) {
    const peer = peers.get(id);
    if (!peer || product.candidate_hash !== peer.candidate_hash) throw Error("Unpaired model");
    const candidates = new Set(peer.symmetry.candidates.map((c) => c.id));
    const symmetry = peer.findings.filter((w) => candidates.has(w.property_id)).length;
    const before = symmetry + product.warnings.length;
    const links = [...resourceEvidenceLinks(product, peer).entries()];
    rows.push({id, symmetry, resource:product.warnings.length, links, before, after:before-links.length});
  }
  summary[split] = {rows, before:rows.reduce((s,r) => s+r.before,0), after:rows.reduce((s,r) => s+r.after,0)};
}
writeFileSync(new URL("./overlap.json", import.meta.url), JSON.stringify(summary,null,2)+"\n");
