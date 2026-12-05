import type {
  DebugAction,
  DebugSelection,
  debugView,
} from "./debugger/selection";
import {
  createContext,
  useContext,
  type Dispatch,
  type ReactNode,
} from "react";
import { createPortal } from "react-dom";
import type { RuleModel, Schemas } from "../api/client";

export type DocumentTab = "editor" | "contracts" | "graph" | "tools";
export type Slot =
  | "files"
  | "run"
  | "explorer"
  | "contracts"
  | "graph"
  | "tools"
  | "inspector"
  | "debug"
  | "validation"
  | "status";
export type WorkspaceSeed = {
  source?: string;
  contract?: Schemas["SemanticRequest"];
};
export interface Execution {
  id: number;
  key: string;
  model: RuleModel;
  goldens: Schemas["Golden"][];
  packet: Schemas["AnalysisPacket"];
}
export interface WorkbenchSession {
  slots: Partial<Record<Slot, HTMLElement | null>>;
  tab: DocumentTab;
  setTab: (tab: DocumentTab) => void;
  seed?: WorkspaceSeed;
  showDebug: () => void;
  showInspector: () => void;
  selectedPath: (string | number)[] | null;
  debug: DebugSelection;
  view: ReturnType<typeof debugView>;
  dispatchDebug: Dispatch<DebugAction>;
  selectPath: (path: (string | number)[] | null) => void;
  intentDirty: (changed: boolean) => void;
}
export const WorkbenchContext = createContext<WorkbenchSession | null>(null);
export const useWorkbench = () => useContext(WorkbenchContext);
export function WorkspaceSlot({
  name,
  children,
}: {
  name: Slot;
  children: ReactNode;
}) {
  const node = useWorkbench()?.slots[name];
  return node ? createPortal(children, node) : null;
}
