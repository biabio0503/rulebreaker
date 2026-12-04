import Ajv2020 from "ajv/dist/2020";
import type { components } from "./contracts";
import schemas from "./schemas.json";
import { request } from "./transport";

export type Schemas = components["schemas"];
export type Project = Schemas["Project"];
export type Revision = Schemas["Revision"];
export type RuleModel = Schemas["Model"];
export type Job = Schemas["Job"];
export type Example = Schemas["Example"];
export type Validation = Schemas["Validated"];

const ajv = new Ajv2020({ strict: false, validateFormats: false });
ajv.addSchema(schemas);

export function decode<K extends keyof Schemas>(
  type: K,
  input: unknown,
): Schemas[K] {
  const validate = ajv.getSchema<Schemas[K]>(
    `${schemas.$id}#/components/schemas/${type}`,
  );
  if (!validate || !validate(input)) {
    throw new Error(
      `백엔드 응답이 ${type} 계약과 일치하지 않습니다. 서버와 앱 버전을 확인하세요.`,
    );
  }
  return input as Schemas[K];
}

export async function one<K extends keyof Schemas>(
  type: K,
  path: string,
  body?: unknown,
  signal?: AbortSignal,
) {
  return decode(type, await request(path, body, signal));
}

async function many<K extends keyof Schemas>(
  type: K,
  path: string,
  signal?: AbortSignal,
) {
  const value = await request(path, undefined, signal);
  if (!Array.isArray(value))
    throw new Error("목록을 불러올 수 없습니다. 서버 버전을 확인하세요.");
  return value.map((item: unknown) => decode(type, item));
}

const id = encodeURIComponent;
export const api = {
  analysisResult: (body: Schemas["SemanticInput"], signal?: AbortSignal) =>
    one(
      "AnalysisPacket",
      "/semantic/result?include_violation_step=true&explanation_version=2",
      body,
      signal,
    ),
  examples: (signal?: AbortSignal) => many("Example", "/examples", signal),
  projects: (signal?: AbortSignal) => many("Project", "/projects", signal),
  project: (key: string, signal?: AbortSignal) =>
    one("Project", `/projects/${id(key)}`, undefined, signal),
  create: (body: Schemas["Create"]) => one("Project", "/projects", body),
  revision: (key: string, signal?: AbortSignal) =>
    one("Revision", `/revisions/${id(key)}`, undefined, signal),
  history: (key: string, signal?: AbortSignal) =>
    many("RevisionSummary", `/projects/${id(key)}/revisions`, signal),
  save: (key: string, body: Schemas["Save"]) =>
    one("Revision", `/projects/${id(key)}/revisions`, body),
  restore: (key: string, parent: string) =>
    one("Revision", `/revisions/${id(key)}/restore`, { parent_id: parent }),
  validate: (source: string, signal?: AbortSignal) =>
    one("Validated", "/validate", { source }, signal),
  render: (ast: RuleModel, signal?: AbortSignal) =>
    one("Validated", "/render-model", { ast }, signal),
  runs: (key: string, signal?: AbortSignal) =>
    many("JobSummary", `/projects/${id(key)}/runs`, signal),
  job: (key: string, signal?: AbortSignal) =>
    one("Job", `/runs/${id(key)}`, undefined, signal),
  cancel: (key: string) => one("Job", `/runs/${id(key)}/cancel`, {}),
};
