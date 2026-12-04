import { decode, type Job } from "./client";
export function readHunt(job: Job | null) {
  return job?.result ? decode("HuntEvidence", job.result) : null;
}
export function isRunning(job: Job | null) {
  return job?.status === "QUEUED" || job?.status === "RUNNING";
}
