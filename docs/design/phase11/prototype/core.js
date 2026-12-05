"use strict";
const captures = window.RULEBREAK_CAPTURES;
const scenes = {
  welcome: "시작 · 예제 라이브러리",
  author: "규칙 작성",
  yaml: "YAML 편집",
  contracts: "설계 계약 작성",
  running: "분석 응답 대기",
  confirmed: "확정 결함",
  risk: "잠재 위험",
  replay: "반례 재생",
  graph: "규칙 의존성 그래프",
  edit: "수동 수정 · 이전 결과",
  compare: "동일 조건 재검증",
  normal: "정상 VIP 예외",
  partial: "탐색 한도 도달",
  invalid: "잘못된 YAML",
  empty: "빈 프로젝트",
  offline: "API 연결 실패",
  game: "커넥트 포",
};
const glyphs = {
  folder: "M3 6h6l2 2h10v12H3z",
  file: "M5 2h9l5 5v15H5z M14 2v6h5",
  code: "m8 7-5 5 5 5 m8-10 5 5-5 5 m-3-14-3 20",
  play: "m7 4 12 8-12 8z",
  pause: "M8 5v14 M16 5v14",
  prev: "m15 5-8 7 8 7",
  next: "m9 5 8 7-8 7",
  first: "M5 5v14 m13-14-9 7 9 7",
  last: "M19 5v14 M6 5l9 7-9 7",
  grid: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  arrow: "M4 12h15 m-6-6 6 6-6 6",
  check: "m4 13 5 5L20 6",
  warn: "m12 3 10 18H2z M12 9v5 M12 17v1",
  issue: "M8 3h8l5 5v8l-5 5H8l-5-5V8z M12 7v6 M12 16v1",
  branch: "M6 6v12 M6 13q12 0 12-7 M4 2h4v4H4z M16 2h4v4h-4z M4 18h4v4H4z",
  graph: "M3 4h5v5H3z M16 4h5v5h-5z M10 16h5v5h-5z M8 6h8 M6 9l5 7 M18 9l-5 7",
  contract: "m12 2 8 3v7q0 6-8 10-8-4-8-10V5z m-4 10 3 3 5-6",
  sliders: "M3 7h7m4 0h7M3 17h10m4 0h4 M10 4v6m4 4v6",
  inspect: "M3 4h18v16H3z M14 4v16",
  expand: "M3 9V3h6 M15 3h6v6 M21 15v6h-6 M9 21H3v-6",
  clock: "M12 3a9 9 0 1 0 .1 0 M12 7v5l4 2",
  search: "M10 3a7 7 0 1 0 .1 0 M16 16l5 5",
  down: "m6 9 6 6 6-6",
  dot: "M12 5a7 7 0 1 0 .1 0",
  close: "m6 6 12 12 M18 6 6 18",
  help: "M12 3a9 9 0 1 0 .1 0 M9 9q2-4 5-1 2 2-2 4v2 M12 17v.5",
  layers: "m12 3 9 5-9 5-9-5z M3 12l9 5 9-5 M3 16l9 5 9-5",
  edit: "M4 16 16 4l4 4L8 20H4z",
  download: "M12 3v12 m-5-5 5 5 5-5 M4 17v4h16v-4",
  state: "M4 5h16v14H4z M8 9h2 M8 14h8",
  book: "M12 6q-4-3-10-1v14q5-2 10 1 4-3 10-1V5q-5-2-10 1z M12 6v14",
  bug: "M7 9h10v6a5 5 0 0 1-10 0z M9 9V7a3 3 0 0 1 6 0v2 M3 10l4 2 M17 12l4-2 M3 17l4-2 M17 15l4 2",
  terminal: "M3 4h18v16H3z m4 4 4 4-4 4 m6 0h4",
  diff: "M3 4h18v16H3z M12 4v16 m-7-8h5 m4 0h5 m-2.5-2.5v5",
  time: "M4 10a8 8 0 1 1 1 8 M4 4v6h6 M12 7v5l3 2",
  key: "M6 7h12v10H6z",
  cash: "M3 6h18v12H3z M10 9h4v6h-4z",
};
const esc = (value) =>
  String(value ?? "—").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const icon = (name) =>
  `<svg aria-hidden="true" class="ico" viewBox="0 0 24 24"><path d="${glyphs[name] || glyphs.dot}"/></svg>`;
const btn = (action, label, symbol = "", cls = "", disabled = false) =>
  `<button type="button" class="btn ${cls}" data-do="${esc(action)}" ${disabled ? "disabled" : ""}>${symbol ? icon(symbol) : ""}${esc(label)}</button>`;
const ib = (action, label, symbol, cls = "flat", disabled = false) =>
  `<button type="button" class="icon-btn ${cls}" data-do="${esc(action)}" aria-label="${esc(label)}" title="${esc(label)}" ${disabled ? "disabled" : ""}>${icon(symbol)}</button>`;
const badge = (label, symbol, tone = "") =>
  `<span class="badge ${tone}">${icon(symbol)}${esc(label)}</span>`;
const sub = (action, label, on) =>
  `<button data-do="${esc(action)}" aria-pressed="${!!on}" class="${on ? "on" : ""}">${esc(label)}</button>`;
const val = (x) =>
  typeof x === "object" && x !== null ? JSON.stringify(x) : String(x ?? "—");
const facts = (pairs) =>
  `<dl class="facts">${pairs.map(([k, v]) => `<dt>${esc(k)}</dt><dd class="mono">${esc(val(v))}</dd>`).join("")}</dl>`;
const labels = {
  read: "읽기",
  write: "쓰기",
  trigger: "실행",
  violated: "위반",
  exercised: "검사됨",
  vacuous: "전제 미성립",
  not_reached_within_bounds: "한도 내 미도달",
};
const actionName = (x) =>
  ({
    apply: "신청",
    pay: "납부",
    cancel: "취소",
    assign_bib: "번호표 발급",
    race: "출발",
  })[x] || x;
const ui = {};
let playback, pendingRun, focusReturn;
function resetScene(key) {
  clearInterval(playback);
  clearTimeout(pendingRun);
  playback = null;
  const dataset =
    {
      risk: "risk",
      game: "game",
      normal: "vip",
      partial: "partial",
      compare: "fixed",
    }[key] || "refund";
  const r = captures[dataset],
    f = r.findings[0];
  const action =
    f?.steps.at(-1)?.action || r.contracts[0]?.action || r.model.actions[0]?.id;
  Object.assign(ui, {
    scene: key,
    dataset,
    action,
    field: "action",
    tab: "source",
    inspect: "findings",
    debug: "replay",
    hasResult: [
      "confirmed",
      "replay",
      "graph",
      "compare",
      "normal",
      "partial",
      "risk",
      "game",
      "edit",
    ].includes(key),
    prior: key === "compare" || key === "edit" ? "refund" : null,
    selected: action,
    layoutPreset: null,
    savedLayout: null,
    contractEdits: {},
    findIndex: 0,
    step: f?.step || 0,
    source: r.source,
    contract: 0,
    pinnedLine: null,
    mode: r.mode,
    limit: r.budget.states,
    tree: true,
    inspector: true,
    deck: ["confirmed", "replay", "risk", "game"].includes(key),
    overlay: "",
    dirty: false,
    previous: false,
    playing: false,
    allValues: false,
    fold: new Set(["state", "invariants"]),
    filter: "",
    editing: false,
    intentDraft: null,
    draftApplied: false,
    transient: "",
    contractDraftText: "",
    welcomeExample: dataset,
  });
  if (key === "replay") ui.action = ui.selected = f.steps[0].action;
  if (key === "author") {
    ui.tab = "form";
    ui.inspector = false;
  }
  if (key === "yaml") {
    ui.editing = true;
    ui.inspector = false;
  }
  if (key === "contracts" || key === "normal") {
    ui.tab = "contracts";
  }
  if (key === "graph") {
    ui.tab = "graph";
  }
  if (key === "edit" || key === "compare") {
    ui.tab = "compare";
    ui.previous = true;
  }
  if (key === "edit") {
    ui.source = captures.fixed.source;
    ui.dirty = true;
  }
  if (key === "invalid") {
    ui.source = "schema_version: 1\nid: event_edition\nstate: [\n";
    ui.editing = true;
    ui.transient = "invalid";
  }
  if (key === "empty") {
    ui.source = "";
    ui.editing = true;
    ui.transient = "empty";
  }
  if (key === "offline") {
    ui.transient = "offline";
  }
  if (key === "running") {
    ui.transient = "waiting";
  }
  if (key === "replay") {
    ui.step = 1;
  }
}
const record = () => captures[ui.dataset];
const finding = () => record().findings[ui.findIndex];
const editingModel = () =>
  Object.values(captures).find((x) => x.source === ui.source)?.model;
const currentAction = () =>
  (editingModel() || record().model).actions.find((a) => a.id === ui.action);
function selectedNode() {
  if (ui.field === "state")
    return record().graph.nodes.find((n) => n.id === "state:" + ui.selected);
  if (ui.field === "invariants") {
    const i = record().model.invariants.indexOf(ui.selected);
    return record().graph.nodes.find(
      (n) => n.path[0] === "invariants" && n.path[1] === i,
    );
  }
  return record().graph.nodes.find((n) => n.id === "action:" + ui.action);
}
function activeLine() {
  if (ui.pinnedLine) return ui.pinnedLine;
  return selectedNode()?.line || 1;
}
function actualLine() {
  if (ui.field !== "action") return;
  return finding()?.locations.find(
    (l) =>
      l.side === "candidate" &&
      l.path[0] === "actions" &&
      record().model.actions[l.path[1]]?.id === ui.action &&
      l.line,
  )?.line;
}
function resultName(r) {
  return (
    {
      CONFIRMED: "확정 결함 발견",
      POTENTIAL_RISK: "잠재 위험 발견",
      PROVEN: "검증 범위 내 결함 미발견",
      INCONCLUSIVE: r.complete ? "일부 계약 판단 보류" : "탐색 미완료",
    }[r.status] || r.status
  );
}
function announce(t) {
  document.getElementById("announcement").textContent = t;
}
