import type { Dispatch, SetStateAction } from "react";
import type { Job, Project, Revision, Schemas } from "./api/client";

export const pages = [
  ["dashboard", "Dashboard", "워크스페이스"],
  ["studio", "Rule Studio", "규칙 설계"],
  ["simulator", "Simulator", "실행 분석"],
  ["hunter", "Exploit Hunter", "실행 분석"],
  ["replay", "Exploit Replay", "실행 분석"],
  ["graph", "Rule Graph", "실행 분석"],
  ["patch", "Patch Lab", "검증 및 이력"],
  ["verify", "Verification", "검증 및 이력"],
  ["history", "Version History", "검증 및 이력"],
  ["report", "Report", "검증 및 이력"],
] as const;
export type Page = (typeof pages)[number][0];
export type Simulation = Schemas["Simulation"];
export type Move = Schemas["GoldenStep"];
export type AnalysisSelection = {
  hunt: Job | null;
  pairIndex: number;
  patch: Job | null;
  verification: Job | null;
  simulation: Simulation | null;
};
export const emptySelection: AnalysisSelection = {
  hunt: null,
  pairIndex: 0,
  patch: null,
  verification: null,
  simulation: null,
};
export type ScreenProps = {
  page: Page;
  project: Project;
  revision: Revision;
  runs: Schemas["JobSummary"][];
  selection: AnalysisSelection;
  setSelection: Dispatch<SetStateAction<AnalysisSelection>>;
  navigate: (page: Page) => void;
  onSave: (r: Revision) => void;
  refreshRuns: () => Promise<void>;
  jumpToSource: (line: number) => void;
};
