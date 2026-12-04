# RuleBreak local API v1

The JSON API lives under `/api/v1`. Identifiers are opaque strings. Source locations use one-based lines and columns. Created times use UTC ISO 8601. OpenAPI at `/openapi.json` describes the installed endpoints. The project and Studio endpoints are covered by the adapter acceptance suite. Process isolation and deadlines have separate integration tests.

## Projects, immutable revisions and Studio

| Request | Body | Response |
| --- | --- | --- |
| GET /health | — | 200 `{"status":"ok"}` |
| GET /examples | — | 200 array of `{id,name,description}` |
| GET /projects | — | 200 array of project summaries, newest first |
| POST /projects | `{name}`, optionally one of `example_id`, `source`, `clone_revision_id` | 201 project summary |
| GET /projects/{id} | — | 200 project summary |
| GET /projects/{id}/revisions | — | 200 array of revision summaries, newest first |
| POST /projects/{id}/revisions | `{source,parent_id,goldens?}`, parent_id is null for first save | 201 immutable revision |
| GET /revisions/{id} | — | 200 immutable revision |
| POST /revisions/{id}/restore | `{parent_id}`, the current head | 201 new immutable revision |
| POST /validate | `{source}` | 200 `{source,ast,sha256,spans}` |
| POST /render-model | `{ast}` | 200 validated YAML, AST, sha256 and spans in the same shape |
| GET /runs/{id} | — | 200 persisted job record with result when available |
| GET /projects/{id}/runs | — | 200 recent run summaries, newest first |
| POST /runs/{id}/cancel | empty JSON object | 200 terminal job record |

A project summary carries `id`, `name`, `head_id` and `created_at`. A bare project has a null head. An example instance creates a first revision and binds its bundled golden scenarios. A clone copies any source revision and its scenarios into a new project. Revision summaries carry `id`, `project_id`, `parent_id`, `sha256`, `created_at`, and `provenance`. A full revision adds original `source`, structured `ast`, and `goldens`. On save, omitting goldens inherits the parent scenarios. Passing an empty list deliberately clears them. Verification requires protected scenarios.

All writes compare the submitted parent revision ID with the current head inside a SQLite transaction. A stale save, restore or patch apply returns 409. Restoring creates a new child with the restored source and scenarios. The restore provenance records the original revision ID. A repeated save with the same AST can have a new revision ID and the same canonical sha256. Schema errors preserve the original project head.

## Analysis workers

Analyses receive an immutable revision ID and bounded settings. A successful enqueue returns 202 with a job record containing `id`, `revision_id`, `kind`, `status`, `bounds`, `engine_version`, and `seed`. Poll `GET /runs/{id}`. The local server enforces a concurrency limit and returns 429 when capacity is full. Jobs run in separate processes. Cancellation terminates the job before returning and records CANCELLED. The process supervisor enforces a wall-clock deadline. An interrupted service records unfinished jobs as FAILED on restart. Terminal results persist with their result digest. Job states are QUEUED, RUNNING, COMPLETE, PARTIAL, FAILED, CANCELLED. Verification reports have a separate PASS/FAIL/INCONCLUSIVE verdict.

Hunt, patch and verification request and result schemas will be bound to the tested core implementations at their respective integration gates. Explicit patch application will require a matching persisted verification for the exact candidate and current revision.

## Local access and diagnostics

Use the loopback server or its Vite development proxy. Browser origins are restricted to the documented loopback API, development and preview ports. A local client without an Origin can call the API. The server checks the Host header and the encoded HTTP request byte budget before JSON decoding, including chunked bodies. Request bodies are capped at 2 MiB. Each decoded YAML source is additionally capped at 256 KiB. Errors contain `code`, `message`, `path`, `details`, and a generated `request_id`. DSL diagnostics include source line and column. Bad YAML returns 400, oversized input 413, invalid JSON structure 422, missing resources 404, stale data 409, and busy workers 429.
