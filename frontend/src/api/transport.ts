/** The API is a same-origin loopback service exposed through the Vite proxy. */
export function record(value: unknown): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new TypeError("API 응답에 필요한 객체가 없습니다.");
  }
  return value as Record<string, unknown>;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly path: (string | number)[] = [],
    public readonly line?: number,
    public readonly column?: number,
    public readonly requestId?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const localBackendHelp =
  "RuleBreak 로컬 백엔드 연결을 확인하세요. 서버를 실행한 뒤 같은 작업을 다시 시도할 수 있습니다.";

export function readProblem(status: number, value: unknown): ApiError {
  let body: Record<string, unknown>;
  try {
    body = record(value);
  } catch {
    if ([500, 502, 503, 504].includes(status))
      return new ApiError(status, "HTTP_ERROR", localBackendHelp);
    return new ApiError(
      status,
      "HTTP_ERROR",
      `요청을 처리하지 못했습니다 (HTTP ${status}).`,
    );
  }
  const details =
    typeof body.details === "object" && body.details !== null
      ? record(body.details)
      : {};
  return new ApiError(
    status,
    String(body.code || "HTTP_ERROR"),
    typeof body.message === "string"
      ? body.message
      : `요청을 처리하지 못했습니다 (HTTP ${status}).`,
    Array.isArray(body.path)
      ? body.path.filter(
          (v): v is string | number =>
            typeof v === "string" || typeof v === "number",
        )
      : [],
    typeof details.line === "number" ? details.line : undefined,
    typeof details.column === "number" ? details.column : undefined,
    typeof body.request_id === "string" ? body.request_id : undefined,
  );
}

export async function request(
  path: string,
  body?: unknown,
  signal?: AbortSignal,
): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch("/api/v1" + path, {
      method: body === undefined ? "GET" : "POST",
      headers:
        body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (signal?.aborted || !(error instanceof TypeError)) throw error;
    throw new ApiError(0, "BACKEND_UNAVAILABLE", localBackendHelp);
  }
  const raw: unknown = await response.json().catch(() => null);
  if (!response.ok) throw readProblem(response.status, raw);
  return raw;
}
