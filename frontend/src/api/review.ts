import { one, type Schemas } from "./client";

const id = encodeURIComponent;
export const reviewApi = {
  graph: (revision: string, signal: AbortSignal) =>
    one("GraphDTO", `/revisions/${id(revision)}/graph`, undefined, signal),
  proof: (run: string, index: number, signal: AbortSignal) =>
    one("ReplayDTO", `/runs/${id(run)}/pairs/${index}`, undefined, signal),
  patch: (data: Schemas["PatchRequest"]) => one("Job", "/runs/patch", data),
  verify: (data: Schemas["VerifyRequest"]) => one("Job", "/runs/verify", data),
  apply: (hash: string, parent: string, verification: string) =>
    one("Revision", `/patches/${id(hash)}/apply`, {
      parent_id: parent,
      verification_id: verification,
    } satisfies Schemas["ApplyRequest"]),
};
