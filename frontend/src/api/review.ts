import { one } from "./client";

const id = encodeURIComponent;
export const reviewApi = {
  graph: (revision: string, signal: AbortSignal) =>
    one("GraphDTO", `/revisions/${id(revision)}/graph`, undefined, signal),
  proof: (run: string, index: number, signal: AbortSignal) =>
    one("ReplayDTO", `/runs/${id(run)}/pairs/${index}`, undefined, signal),
};
