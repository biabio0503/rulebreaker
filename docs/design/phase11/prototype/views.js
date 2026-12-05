"use strict";
function welcomeView() {
  const f = captures.refund.findings[0];
  return `<main id="editor-area" tabindex="-1" class="welcome-page"><div class="welcome-inner">
    <div class="path">${icon("folder")} RuleBreak ${icon("next")} 시작</div>
    <div class="welcome-heading"><div class="eyebrow">Rule Debugger</div><h1>규칙에도 디버거가 필요하다.</h1>
    <p>지켜야 할 조건을 정하고, 그 조건이 깨지는 행동을 한 수씩 재생하세요.</p></div>
    <div class="welcome-grid"><section class="welcome-copy">${badge("대표 예제 · 행사 운영", "book", "okay")}
    <h2>행사 참가비 환불</h2><p>취소하면 잔액은 1만큼 늘어야 합니다. 신청부터 취소까지 따라가며 실제 지급액을 확인하세요.</p>
    ${btn("example-refund", "환불 예제 열기", "arrow", "primary")}</section>
    <section class="receipt"><div class="eyebrow">반례 미리보기 · 실제 분석 캡처</div>
    <div class="timeline">${f.steps.map((s, i) => `<span class="node ${i === f.step - 1 ? "violation" : ""}">${esc(s.action)}</span>`).join('<span class="connector"></span>')}</div>
    <div class="money"><small>cash</small> ${esc(f.observations.pre_cash)} <span class="muted">→</span> <span class="bad">${esc(f.observations.post_cash)}</span><small>계약 기대값 2</small></div>
    </section></div><section class="examples"><div class="row-between"><h2>다른 작업 열기</h2>${btn("help", "빠른 시작", "help", "flat")}</div>
    ${[
      [
        "vip",
        "contract",
        "축제 VIP 초대 입장",
        "티켓 없이 입장할 수 있는 정상 예외 · 외부 계약 2개",
      ],
      [
        "game",
        "grid",
        "커넥트 포 · 마지막 네 칸",
        "차례를 어긴 한 수 재생 · 규칙에 포함된 검증 의무",
      ],
      ["empty", "file", "빈 프로젝트", "YAML 초안으로 시작"],
    ]
      .map(
        ([k, i, t, h]) =>
          `<button class="example-row" data-do="example-${k}"><span class="tile-icon">${icon(i)}</span><strong>${t}</strong><small>${h}</small>${icon("arrow")}</button>`,
      )
      .join("")}
    </section></div></main>`;
}
function toolbar() {
  return `<header class="toolbar"><button class="brand" data-do="home" aria-label="RuleBreak 시작 화면"><img src="../../../../frontend/src/brand.svg" alt="">RuleBreak</button>
  <span class="proto-label">DESIGN PREVIEW</span><span class="dash project-crumb"></span>
  <span class="project-name">${ui.scene === "welcome" ? "규칙 디버거" : ui.scene === "empty" ? "새 프로젝트" : esc(record().title)}</span>
  <span class="grow"></span>${btn("scenes", "화면 목록", "layers", "flat")}
  ${
    ui.scene === "welcome"
      ? ""
      : `${ib("settings", "분석 설정", "sliders")}<span class="mode-name small soft">${ui.mode === "B" ? "설계 의도 검증" : "기본 규칙 분석"}</span>
  ${btn("run", ui.transient === "waiting" ? "응답 대기 중" : ui.previous && ui.limit === record().budget.states && ui.mode === record().mode && !Object.keys(ui.contractEdits).length ? "동일 조건 재검증" : "분석 실행", "play", "primary", ui.transient === "waiting" || !ui.source.trim() || ui.transient === "invalid")}`
  }</header>`;
}
function railView() {
  return `<nav class="rail" aria-label="작업 영역 도구">${ib("home", "시작 · 예제", "grid", ui.scene === "welcome" ? "on" : "flat")}
    ${ui.scene === "welcome" ? "" : `${ib("tree", "탐색기 열기 또는 접기", "folder", ui.tree ? "on" : "flat")}${ib("search", "모델 항목 찾기", "search")}${ib("inspector", "분석 검사기 열기 또는 접기", "inspect", ui.inspector ? "on" : "flat")}${ib("deck", "디버그 패널 열기 또는 접기", "terminal", ui.deck ? "on" : "flat")}`}
    <span class="grow"></span>${ib("help", "사용 가이드", "help")}</nav>`;
}
function split(which, label) {
  return `<span tabindex="0" role="separator" aria-label="${label}" aria-orientation="${which === "debug" ? "horizontal" : "vertical"}" class="${which === "debug" ? "rowsplit" : "colsplit"}" data-split="${which}"></span>`;
}
function explorerView() {
  const r = record(),
    m = editingModel();
  const groups = m
    ? [
        ["state", "상태 변수", Object.keys(m.state), "state"],
        ["action", "행동 규칙", m.actions.map((a) => a.id), "branch"],
        ["contract", "설계 계약", r.contracts.map((c) => c.id), "contract"],
        ["invariants", "불변식", m.invariants || [], "check"],
      ]
    : [];
  return `<aside class="explorer" aria-label="규칙 탐색기"><div class="titlebar"><strong>규칙 탐색기</strong>${ib("tree", "탐색기 접기", "close")}</div>
    <div class="tree scroll"><div class="tree-root">${icon("folder")}${esc(m?.id || "편집 중인 문서")}</div>
    ${groups
      .map(
        ([
          k,
          t,
          ids,
          s,
        ]) => `<div class="tree-group"><button class="group-title" aria-expanded="${!ui.fold.has(k)}" data-do="fold:${k}">${icon(ui.fold.has(k) ? "next" : "down")} ${t}<span>${ids.length}</span></button>
    ${ui.fold.has(k) ? "" : ids.map((id, index) => `<button class="nav-item ${ui.field === k && (ui.selected === id || (k === "action" && ui.action === id) || (k === "contract" && ui.contract === index)) ? "active" : ""}" data-do="pick:${k}:${index}">${icon(s)} ${esc(typeof id === "string" ? id : val(id))}</button>`).join("")}</div>`,
      )
      .join("")}
    ${!m ? '<p class="small muted">유효한 원문을 선택하면 구조를 표시합니다.</p>' : ""}</div>${split("explorer", "탐색기 너비")}</aside>`;
}
function colorLine(s) {
  const match = /^(\s*-?\s*)([\w.-]+)(:\s*)(.*)$/.exec(s);
  return match
    ? `${esc(match[1])}<span class="syntax-key">${esc(match[2])}</span>${esc(match[3])}<span class="syntax-value">${esc(match[4])}</span>`
    : esc(s);
}
function sourceView() {
  if (
    ui.field === "contract" &&
    !ui.editing &&
    record().contracts[ui.contract]
  ) {
    const c = { ...record().contracts[ui.contract] };
    if (ui.contractEdits[ui.contract] !== undefined)
      c.expect = ui.contractEdits[ui.contract];
    return `<div class="editor-heading"><div class="eyebrow">독립 설계 의도</div><h2>${esc(c.id)}</h2><p>현재 계약에 제출할 형식 표현입니다.</p></div><div class="code-box"><div class="code-head">${icon("contract")} intent · properties[${ui.contract}]</div><pre class="contract-expression">${esc(JSON.stringify(c, null, 2))}</pre></div><div class="code-foot">${btn("tab:contracts", "계약 편집", "edit")}</div>`;
  }
  if (ui.editing || !ui.source || !editingModel()) {
    return `<div class="editor-heading"><h1>model.yaml</h1><p>현재 원문을 편집합니다. 캡처와 일치하는 입력은 기록된 분석을 재현할 수 있습니다.</p></div>
    <label for="yaml-source" class="field-label">YAML 원문</label><textarea spellcheck="false" id="yaml-source" class="editor-text">${esc(ui.source)}</textarea>
    <div class="code-foot">${btn("apply-source", "원문 적용", "check")}${btn("import", "YAML 열기", "folder")}</div>`;
  }
  const lines = ui.source.split("\n"),
    start = Math.max(0, activeLine() - 1);
  const hit = ui.pinnedLine || (ui.hasResult && !ui.dirty && actualLine());
  const kind = ui.pinnedLine
    ? "site"
    : finding()?.certainty === "POTENTIAL_RISK"
      ? "risk"
      : "confirmed";
  const next = lines.findIndex(
    (line, i) => i > start && /^(?:- id:|[a-z_]+:)/.test(line),
  );
  const clip = lines.slice(
    start,
    Math.min(
      next > start ? next : lines.length,
      start + Math.min(12, Math.max(8, (hit || 0) - start + 2)),
    ),
  );
  return `<div class="editor-heading"><div class="eyebrow">${ui.pinnedLine ? "선택한 원문 위치" : "행동 규칙"}</div><div class="row"><h1>${esc(ui.pinnedLine ? ui.locationLabel : ui.action)}</h1>${ui.pinnedLine ? badge("L" + ui.pinnedLine, "file") : badge(actionName(ui.action), "branch")}</div>
    <p>${ui.pinnedLine ? "같은 판본에서 선택한 노드 또는 후보의 원문을 확인합니다." : ui.action === "cancel" ? "납부한 참가자가 출발 전에 취소할 때 적용하는 조건과 효과입니다." : "선택한 행동의 실행 조건과 상태 변경을 확인하세요."}</p></div>
    <div class="code-box"><div class="code-head">${icon("code")} model.yaml <span class="grow"></span><span class="muted">L${start + 1}–${start + clip.length}</span></div>
    <div class="code-body">${clip.map((line, i) => `<div class="code-line ${i + start + 1 === hit ? "hit " + kind : ""}"><span class="ln">${i + start + 1}</span><pre>${colorLine(line)}</pre></div>`).join("")}</div></div>
    <div class="code-foot"><span class="small ${hit ? (kind === "site" ? "blue" : kind === "risk" ? "warn" : "bad") : "muted"}">${hit ? `${icon(kind === "site" ? "file" : kind === "risk" ? "warn" : "issue")} ${ui.pinnedLine ? "선택 위치" : "분석 근거"} · L${hit}` : "선택한 규칙의 원문 발췌"}</span>${btn("edit-source", "원문 편집", "edit")}</div>`;
}
function formView() {
  const m = editingModel(),
    a = currentAction();
  if (!m)
    return `<p class="notice warn">현재 초안의 폼 투영을 확인할 수 없습니다. YAML 원문에서 계속 편집하세요.</p>`;
  if (ui.field === "state" && m.state[ui.selected]) {
    const v = m.state[ui.selected];
    return `<div class="editor-heading"><div class="eyebrow">상태 변수</div><h1>${esc(ui.selected)}</h1></div>${facts(Object.entries(v))}${btn("edit-source", "YAML에서 편집", "edit")}`;
  }
  if (ui.field === "invariants")
    return `<h2>상태 불변식</h2><p class="spaced mono boxed" style="padding:12px">${esc(ui.selected)}</p>${btn("edit-source", "YAML에서 편집", "edit")}`;
  if (!a) return "";
  const editable =
    ui.action === "cancel" &&
    ["refund", "fixed", "partial"].includes(ui.dataset);
  return `<div class="editor-heading"><div class="eyebrow">행동 편집기</div><div class="row"><h1>${esc(a.id)}</h1>${badge(actionName(a.id), "branch")}</div></div>
  <label class="field-label">실행 조건 <span class="muted mono">guard</span></label><div class="boxed mono" style="padding:8px 12px">${esc(val(a.guard))}</div>
  <h3 class="section-label">상태 변경 효과</h3><div class="boxed"><table><thead><tr><th>대상</th><th>적용할 값</th></tr></thead><tbody>${a.effects.map((e) => `<tr><td class="mono">${esc(e.set ?? Object.keys(e)[0])}</td><td>${editable && e.set === "cash" ? `<input id="cash-effect" class="input mono" aria-label="cash 효과 수식" value="${esc(e.value)}">` : `<code>${esc(val(e.value ?? e))}</code>`}</td></tr>`).join("")}</tbody></table></div>
  <div class="code-foot"><p class="small">효과는 행동 직전의 값으로 함께 계산됩니다.</p>${editable ? btn("apply-effect", "효과 반영", "check") : btn("edit-source", "원문 편집", "edit")}</div>`;
}
function contractsView() {
  const r = record(),
    list = r.contracts;
  if (!list.length)
    return `<h2>별도 설계 계약 없음</h2><p class="spaced">기본 규칙 분석에서는 모델에 포함된 의무를 검사합니다.</p>`;
  const c = list[ui.contract] || list[0];
  return `<div class="editor-heading"><div class="eyebrow">Design contracts</div><h2>지켜야 할 조건</h2><p>언제, 어떤 행동에서, 무엇이 참이어야 하는지 정합니다.</p></div>
    <label class="field-label" for="contract-id">설계 계약</label><select id="contract-id">${list.map((x, i) => `<option value="${i}" ${c === x ? "selected" : ""}>${esc(x.id)}</option>`).join("")}</select>
    <div class="form-pair"><div><span class="field-label">대상 행동</span><div class="rule-ref mono">${icon("branch")}${esc(c.action)}</div></div><div><span class="field-label">조건 종류</span><div class="rule-ref">${icon("contract")}${c.kind === "transition" ? "행동 전후 조건" : "행동 허용 조건"}</div></div></div>
    <label class="field-label" for="expect">반드시 성립할 식</label><input id="expect" class="input mono" value="${esc(ui.intentDraft ?? c.expect)}">
    <div class="notice spaced">${esc(c.id === "refund_amount" ? "취소한 뒤의 잔액은 직전 잔액보다 정확히 1만큼 커야 합니다." : c.id === "entry_pass" ? "티켓 또는 VIP 초대 중 하나가 있으면 입장을 허용합니다." : c.source)}</div>
    <div class="code-foot"><span class="muted small">${c.when ? "적용 전제 · " + esc(c.when) : "해당 행동에 적용"}</span>${btn("apply-contract", "조건 반영", "check")}</div>`;
}
function graphDiagram(g, edges, action, nodes) {
  const readIds = [
    ...new Set(edges.filter((e) => e.kind === "read").map((e) => e.source)),
  ];
  const writeIds = [
    ...new Set(edges.filter((e) => e.kind === "write").map((e) => e.target)),
  ];
  const effects = [
    ...new Set(
      edges
        .filter((e) => e.kind === "trigger" && e.source === `action:${action}`)
        .map((e) => e.target),
    ),
  ];
  const groups = [readIds, [`action:${action}`], effects, writeIds];
  const tracks = ["읽는 값", "행동", "효과", "변경 대상"];
  const h = Math.max(180, Math.max(...groups.map((g) => g.length)) * 58 + 28);
  function at(column, id) {
    const row = groups[column].indexOf(id);
    if (row < 0) return null;
    return {
      x: 24 + column * 192,
      y: 30 + ((row + 0.5) * (h - 36)) / groups[column].length,
    };
  }
  const links = edges
    .map((e) => {
      const fromColumn = e.kind === "read" ? 0 : e.kind === "trigger" ? 1 : 2;
      const toColumn =
        e.kind === "write" ? 3 : e.target === `action:${action}` ? 1 : 2;
      const s = at(fromColumn, e.source),
        t = at(toColumn, e.target);
      if (!s || !t) return "";
      const x = s.x + 120,
        mid = (x + t.x) / 2;
      return `<path class="edge-${esc(e.kind)}" d="M${x},${s.y} C${mid},${s.y} ${mid},${t.y} ${t.x - 3},${t.y}" marker-end="url(#arrow-${esc(e.kind)})"><title>${esc(nodes.get(e.source)?.label)} → ${esc(labels[e.kind])} → ${esc(nodes.get(e.target)?.label)}</title></path>`;
    })
    .join("");
  return `<div class="graph-canvas" aria-label="선택한 행동의 정적 의존 관계"><div class="graph-board" style="height:${h}px">
    <svg viewBox="0 0 746 ${h}" preserveAspectRatio="none" aria-hidden="true"><defs>${["read", "trigger", "write"].map((k) => `<marker id="arrow-${k}" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path d="M0 0L5 2.5L0 5" class="tip-${k}"/></marker>`).join("")}</defs>${links}</svg>
    ${groups
      .map(
        (group, col) =>
          `<span class="graph-caption" style="left:${((24 + col * 192) / 746) * 100}%">${tracks[col]}</span>${group
            .map((id) => {
              const v = nodes.get(id),
                pos = at(col, id);
              return `<button class="map-node col-${col}" style="left:${(pos.x / 746) * 100}%;top:${pos.y}px" data-do="line:${v.line}" title="${esc(v.label)} · L${v.line}">${icon(col === 1 ? "branch" : col === 2 ? "code" : "state")}<span>${esc(v.label)}</span></button>`;
            })
            .join("")}`,
      )
      .join("")}
  </div></div>`;
}
function graphView() {
  const g = record().graph,
    a = ui.action;
  if (ui.dirty)
    return `<p class="notice warn">편집 중인 원문과 저장 판본의 지문이 다릅니다. 새 판본의 그래프가 필요합니다.</p>`;
  const nodes = new Map(g.nodes.map((n) => [n.id, n]));
  const within = (n) => n === `action:${a}` || n.startsWith(`${a}.`);
  const edges = g.edges.filter((e) => within(e.source) || within(e.target));
  const node = (id) =>
    `<button class="graph-node" data-do="line:${nodes.get(id)?.line || 1}">${esc(nodes.get(id)?.label || id)}</button>`;
  return `<div class="editor-heading"><div class="eyebrow">Rule graph</div><h2>규칙 의존성 그래프</h2><p>저장 판본에서 ${esc(a)} 및 그 효과에 연결된 관계를 표시합니다.</p></div>
    ${graphDiagram(g, edges, a, nodes)}<details class="spaced"><summary>간선 목록 · ${edges.length}개</summary><div class="graph-flow">${edges.map((e) => `<div class="graph-edge">${node(e.source)}<span class="muted">─ ${esc(labels[e.kind] || e.kind)} →</span>${node(e.target)}</div>`).join("") || "이 행동에 연결된 간선이 없습니다."}</div></details><p class="muted small">노드를 선택하면 같은 원문의 위치로 이동합니다. 간선은 정적 참조를 나타냅니다.</p>`;
}
function compareView() {
  const old = captures.refund,
    n = captures.fixed,
    done = ui.hasResult && !ui.dirty && ui.dataset === "fixed";
  const oldVal = old.source.split("\n")[63],
    newVal = ui.source.split("\n")[63];
  return `<div class="editor-heading"><div class="eyebrow">Revision comparison</div><h2>환불 효과 수정 및 재검증</h2><p>원래 규칙과 현재 편집본의 동일 위치를 비교합니다.</p></div>
    <div class="code-box"><div class="code-head">${icon("diff")} model.yaml · L64</div><div class="diff-line del">− ${esc(oldVal?.trim())}</div><div class="diff-line add">+ ${esc(newVal?.trim())}</div></div>
    <div class="ins-block spaced">${facts([
      ["이전 모델", old.hash.slice(0, 12)],
      ["현재 모델", done ? n.hash.slice(0, 12) : "편집 중"],
      [
        "분석 조건",
        done && old.contractHash === n.contractHash
          ? "동일 · 계약 / 예산 / 옵션"
          : "이전 실행의 조건 유지",
      ],
    ])}</div>${btn("previous", "이전 실행 열람", "time")}
    ${done ? `<div class="notice"><strong>이전 환불 위반 미재현</strong><p>refund_amount 검사 ${n.coverage.refund_amount.checks}회, 위반 ${n.coverage.refund_amount.violations}회. 추가 발견 0건. 별도 계약 large_bib_deposit는 전제가 성립하지 않았습니다.</p></div>` : `<div class="notice warn">이전 분석 결과를 보관하고 있습니다. 현재 편집본으로 같은 조건에서 다시 확인하세요.</div>`}`;
}
function editorView() {
  const r = record();
  const tabs = [
    ["form", "규칙 편집", "edit"],
    ["source", "YAML", "code"],
    ["contracts", "설계 계약", "contract"],
    ["graph", "그래프", "graph"],
  ];
  if (
    ui.previous &&
    (ui.dirty ? ui.dataset : ui.prior) === "refund" &&
    ui.source === captures.fixed.source &&
    ui.mode === "B" &&
    ui.limit === captures.refund.budget.states &&
    !Object.keys(ui.contractEdits).length
  )
    tabs.push(["compare", "변경 비교", "diff"]);
  const path =
    ui.tab === "contracts"
      ? "properties"
      : ui.tab === "compare"
        ? "revisions"
        : ui.tab === "graph"
          ? "graph"
          : ui.pinnedLine
            ? "model.yaml"
            : ui.field === "state"
              ? "state"
              : "actions";
  return `<main class="edit-area" id="editor-area" tabindex="-1"><nav class="tabs" aria-label="편집 도구">${tabs.map(([k, l, i]) => `<button class="tab ${ui.tab === k ? "on" : ""}" data-do="tab:${k}" aria-pressed="${ui.tab === k}">${icon(i)}${l}</button>`).join("")}${ib("focus-editor", "편집기 집중 모드", "expand")}</nav>
    <div class="editor-scroll scroll"><div class="path">${icon("folder")}${esc(ui.scene === "empty" ? "새 프로젝트" : r.model.id)} ${icon("next")} ${path} ${ui.scene === "empty" ? "" : `${icon("next")} ${esc(ui.tab === "contracts" ? r.contracts[ui.contract]?.id || "—" : ui.pinnedLine ? "L" + ui.pinnedLine : ui.field === "state" ? ui.selected : ui.action)}`}</div>
    ${{ source: sourceView, form: formView, contracts: contractsView, graph: graphView, compare: compareView }[ui.tab]()}</div></main>`;
}
function coverageView(r) {
  return Object.keys(r.coverage).length
    ? `<h3 class="section-label">계약별 적용 범위</h3>${Object.entries(
        r.coverage,
      )
        .map(
          ([id, c]) =>
            `<div class="ins-block"><div class="row-between wrap"><code>${esc(id)}</code><span class="small ${c.status === "violated" ? "bad" : c.status === "exercised" ? "mint" : "warn"}">${esc(labels[c.status] || c.status)}</span></div><p class="small">기회 ${c.opportunities} · 전제 성립 ${c.antecedent_true} · 검사 ${c.checks} · 위반 ${c.violations}</p></div>`,
        )
        .join("")}`
    : `<p class="empty">이 실행에 별도 계약 커버리지가 없습니다.</p>`;
}
function inspectorContent() {
  const r = record(),
    f = finding();
  if (ui.transient === "waiting")
    return `<div class="empty stack">${badge("응답 대기", "clock")}<h2>분석 결과를 기다리는 중</h2><p>진행률을 제공하지 않는 요청입니다. 아래 버튼은 브라우저의 응답 대기를 해제합니다.</p>${btn("stop-wait", "응답 대기 취소", "close")}${ui.scene === "running" ? btn("finish-wait", "완료 화면 검토", "next") : ""}</div>`;
  if (ui.transient === "offline")
    return `<div class="empty stack">${badge("연결 실패 · 설계 예시", "warn", "warn")}<h2>로컬 API에 연결할 수 없습니다</h2><p>서버 연결을 확인한 뒤 다시 시도하세요. 편집 원문은 유지됩니다.</p>${btn("retry", "연결 복구 화면 보기", "time")}</div>`;
  if (["invalid", "empty", "unknown"].includes(ui.transient))
    return `<div class="empty stack">${badge(ui.transient === "invalid" ? "YAML 구문 오류" : ui.transient === "empty" ? "새 프로젝트" : "초안 보관", "file", ui.transient === "invalid" ? "bad" : "")}<h2>${ui.transient === "invalid" ? "열린 목록을 닫아 주세요" : ui.transient === "empty" ? "규칙을 작성해 주세요" : "이 입력의 캡처가 없습니다"}</h2><p>${ui.transient === "invalid" ? "설계 예시 · state 목록의 닫는 괄호가 없습니다. 원문은 보존됩니다." : ui.transient === "empty" ? "YAML 파일을 열거나 대표 예제에서 시작하세요." : "입력값을 보존했습니다. 실제 제품의 로컬 분석기에서 이 초안을 검사할 수 있습니다."}</p>${btn("export-source", "현재 원문 내보내기", "download")}</div>`;
  if (ui.dirty && ui.hasResult)
    return `<div class="empty stack">${badge("이전 모델 결과", "time", "warn")}<h2>편집 후 재검증 필요</h2><p>서로 다른 입력의 증거가 섞이지 않도록 이전 실행을 별도로 보관합니다.</p>${facts(
      [
        ["이전 모델", r.hash.slice(0, 12)],
        ["이전 총평", resultName(r)],
      ],
    )}${btn("previous", "이전 실행 열람", "time")}${btn("run", ui.limit === r.budget.states && ui.mode === r.mode && !Object.keys(ui.contractEdits).length ? "동일 조건 재검증" : "변경된 조건으로 실행", "play", "primary")}</div>`;
  if (!ui.hasResult)
    return `<div class="empty stack"><span class="blank-icon">${icon("inspect")}</span><h2>분석 실행 전</h2><p>모델과 설계 계약을 확인한 뒤 분석을 실행하면 이곳에서 증거를 조사할 수 있습니다.</p>${facts(
      [
        ["모드", ui.mode],
        ["상태 한도", ui.limit],
        ["깊이 한도", r.budget.depth],
      ],
    )}</div>`;
  const tone =
    r.status === "CONFIRMED" ? "bad" : r.status === "PROVEN" ? "okay" : "warn";
  let detail = "";
  if (ui.inspect === "coverage") detail = coverageView(r);
  else if (ui.inspect === "scope")
    detail = `<div class="ins-block">${facts([
      ["결과", r.status],
      ["범위", r.extent],
      ["종료 사유", r.reason],
      ["최대 깊이", r.budget.depth],
      ["상태 한도", r.budget.states],
      ["행동 검사 한도", r.budget.transitions],
      ["시간 한도", r.budget.seconds + " s"],
      ["모델", r.hash.slice(0, 12)],
      ["입력 조건", r.contractHash.slice(0, 12)],
    ])}</div>`;
  else if (ui.inspect === "causes")
    detail = f
      ? `<div class="ins-block"><h3>원인 후보 ${f.causes.length}개</h3><p class="small">보호 수순 ${f.causeAnalysis.protected_checked} · 지지된 최소 집합 ${f.causeAnalysis.minimal_sets.length}개</p></div>${f.causes.map((c) => `<button class="rule-ref" data-do="line:${c.line || 1}"><code>${esc(c.path.join("."))}</code><span>L${esc(c.line)}</span></button>`).join("")}`
      : "<p class='empty'>조사할 발견이 없습니다.</p>";
  else if (f)
    detail = `${r.findings.map((v, i) => `<button class="finding ${i === ui.findIndex ? "active" : ""} ${v.certainty === "POTENTIAL_RISK" ? "risk" : ""}" data-do="finding:${i}"><span class="${tone}">${icon(v.certainty === "CONFIRMED" ? "issue" : "warn")}</span><span><strong>${esc(v.title)}</strong><small>${esc(v.property)}</small></span></button>`).join("")}
  ${f.property === "refund_amount" ? `<div class="ins-block"><h3>취소 후 잔액</h3><div class="money compact"><small>기대</small>2 <small>관측</small><span class="bad">${esc(f.observations.post_cash)}</span></div><p class="small muted">행동 직전 잔액 ${esc(f.observations.pre_cash)}에 1을 더하는 계약입니다.</p></div>` : ""}
  <div class="ins-block"><h3>${f.certainty === "POTENTIAL_RISK" ? "추론 조건과 관측" : "위반 조건과 관측"}</h3><div class="boxed mono" style="padding:8px;font-size:12px">${esc(val(f.condition.expect))}</div>
  <div class="spaced">${facts([["기대 판정", f.expected], ["관측 판정", f.observed], ...Object.entries(f.observations)])}</div></div>
  ${f.certainty === "POTENTIAL_RISK" ? '<p class="notice warn">유사 행동의 권한이 같다는 가정이 필요합니다. 역할이나 비용의 차이를 확인하세요.</p>' : ""}
  <div class="stack-s">${btn("reveal-replay", "반례 재생 · " + f.steps.length + "수", "play")}${btn("link-rule", "관련 규칙으로 이동", "branch", "flat")}</div>`;
  else if (!r.complete)
    detail = `<div class="empty stack"><h3>상태 한도 ${r.budget.states} 도달</h3><p>탐색하지 않은 경로가 남았습니다. 이번 범위에서 반례를 확보하지 못했습니다.</p>${btn("settings", "탐색 한도 조정", "sliders")}</div>`;
  else if (r.normalPath)
    detail = `<div class="empty stack"><h3>정상 예외 확인</h3><code>${r.normalPath.moves.map((x) => esc(x.action)).join(" → ")}</code><p>티켓 없이 초대를 제시한 뒤 입장했습니다. 두 행동 모두 시뮬레이터가 허용했습니다.</p>${coverageView(r)}</div>`;
  else detail = coverageView(r);
  return `<div class="result-head">${badge(r.complete ? "도달 공간 탐색 완료" : "부분 탐색", "" + (r.complete ? "check" : "clock"), r.complete ? "okay" : "warn")}
  <h2 class="${tone}">${esc(resultName(r))}</h2><div class="statline"><span>상태 <b>${r.states}</b></span><span>행동 검사 <b>${r.transitions}</b></span><span>발견 <b>${r.findings.length}</b></span></div></div>
  <div class="ins-tabs">${[
    ["findings", "발견"],
    ["causes", "원인 후보"],
    ["coverage", "커버리지"],
    ["scope", "범위"],
  ]
    .map(([k, t]) => sub("inspect:" + k, t, ui.inspect === k))
    .join("")}</div>${detail}`;
}
function inspectorView() {
  return `<aside class="inspector" aria-label="분석 검사기"><div class="titlebar"><strong>${icon("inspect")} 분석 검사기</strong><div class="flex">${ib("focus-inspector", "검사기 확장 보기", "expand")}${ib("export", "표시용 분석 캡처 내보내기", "download", "flat", !ui.hasResult || ui.dirty)}${ib("inspector", "검사기 접기", "close")}</div></div><div class="ins-scroll scroll">${inspectorContent()}</div>${split("inspector", "검사기 너비")}</aside>`;
}
function replayView() {
  const f = finding();
  if (!ui.hasResult || ui.dirty || !f?.steps.length)
    return `<p class="empty">현재 입력에 재생할 반례가 없습니다.</p>`;
  const n = ui.step,
    s = f.steps[Math.max(0, n - 1)],
    risk = f.certainty === "POTENTIAL_RISK";
  const before = s.before,
    after = n ? s.after : before;
  const allKeys = Object.keys(after);
  const related = record().coverage[f.property]?.checked_variables || [];
  const fields = allKeys
    .filter((k) => ui.allValues || !n || before[k] !== after[k])
    .sort((a, b) => related.includes(b) - related.includes(a));
  return `<div class="row-between wrap"><div class="row"><span class="eyebrow">행동 타임라인</span><code class="small">${n} / ${f.steps.length}</code></div><div class="transport">
  ${ib("step:0", "처음 상태", "first", "flat", n === 0)}${ib("step:" + (n - 1), "이전 수", "prev", "flat", n === 0)}${ib("autoplay", ui.playing ? "일시정지" : "자동 재생", ui.playing ? "pause" : "play")}${ib("step:" + (n + 1), "다음 수", "next", "flat", n === f.steps.length)}${ib("step:" + f.steps.length, "마지막 수", "last", "flat", n === f.steps.length)}</div></div>
  <div class="timeline">${["초기", ...f.steps.map((x) => x.action)].map((a, i) => `<button class="node ${n === i ? "on" : ""} ${i === f.step ? (risk ? "risk-node" : "violation") : ""}" data-do="step:${i}" aria-current="${n === i ? "step" : "false"}"><span class="circle">${i}</span>${esc(a)}${i === f.step ? icon(risk ? "warn" : "issue") : ""}</button>`).join('<span class="connector"></span>')}</div>
  <div class="row-between"><h3>${n === 0 ? "초기 상태" : `상태 변화 <span class="muted small mono">${esc(s.actor)} / ${esc(s.action)}</span>`}</h3><label class="small soft"><input id="all-values" type="checkbox" ${ui.allValues ? "checked" : ""}> 전체 변수</label></div>
  <table><thead><tr><th>변수</th><th>이전</th><th>이후</th><th>변화</th></tr></thead><tbody>${fields
    .map((k) => {
      const change = before[k] !== after[k],
        linked = related.includes(k) && f.step === n;
      const d =
        change && typeof before[k] === "number" && typeof after[k] === "number"
          ? after[k] - before[k]
          : null;
      return `<tr class="${linked ? "related" : ""}"><td class="mono">${esc(k)}</td><td class="mono">${esc(before[k])}</td><td class="mono">${esc(after[k])}</td><td class="delta ${linked ? "related" : ""}">${d !== null ? (d > 0 ? "+" : "") + d : change ? "변경" : "—"}${linked ? " · 위반 근거" : ""}</td></tr>`;
    })
    .join("")}</tbody></table>`;
}
function debugView() {
  let content;
  if (ui.debug === "replay") content = replayView();
  else if (ui.debug === "problems")
    content =
      ui.transient === "invalid"
        ? `<p class="notice bad">YAML 구문 오류 · state 배열이 닫히지 않았습니다. 원문 3행을 확인하세요.</p>`
        : `<p class="small">입력 진단과 분석 발견을 구분합니다.</p>${
            ui.hasResult && !ui.dirty
              ? record()
                  .findings.map(
                    (f) =>
                      `<p class="notice">${esc(f.certainty)} · ${esc(f.title)}</p>`,
                  )
                  .join("") || "이 실행의 발견 0건"
              : "현재 실행 결과 없음"
          }`;
  else
    content =
      ui.hasResult && !ui.dirty
        ? facts([
            ["입력 원문 SHA-256", record().sourceHash],
            ["종료 사유", record().reason],
            ["탐색 범위", record().extent],
          ])
        : '<p class="small">현재 입력의 분석 진단이 없습니다.</p>';
  return `<section class="debug" aria-label="디버그 패널">${split("debug", "디버그 패널 높이")}<div class="titlebar"><div class="row"><strong class="wide">${icon("terminal")} 디버그</strong><div class="subtabs">${[
    ["replay", "반례 재생"],
    ["problems", "문제"],
    ["logs", "진단"],
  ]
    .map(([k, t]) => sub("debug:" + k, t, ui.debug === k))
    .join(
      "",
    )}</div></div><div class="row">${ib("focus-replay", "반례 집중 모드", "expand")}${ib("deck", "디버그 패널 접기", "down")}</div></div><div class="debug-body scroll">${content}</div></section>`;
}
function statusView() {
  let status =
    ui.transient === "waiting"
      ? "응답 대기"
      : ui.transient === "invalid"
        ? "YAML 오류"
        : ui.dirty
          ? "편집 중"
          : ui.hasResult
            ? record().complete
              ? "탐색 완료"
              : "부분 탐색"
            : "분석 전";
  return `<footer class="statusbar"><span class="mint">${icon("layers")} 설계 프로토타입</span><span>오프라인 캡처</span><span class="grow"></span>${ui.scene === "welcome" ? "" : `<span class="wide">${icon("branch")}${esc(ui.mode)} · ${ui.mode === "B" ? "설계 의도" : "기본 규칙"}</span><span>${icon("dot")}${esc(status)}</span>`}</footer>`;
}
