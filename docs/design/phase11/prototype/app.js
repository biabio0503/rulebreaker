"use strict";
const app = document.getElementById("app"),
  dialog = document.getElementById("dialog");
let currentRoute = location.hash;
let authorizedRoute = false;
const narrow = () => window.matchMedia("(max-width:930px)").matches;
function paint() {
  const previous = document.activeElement,
    cmd = previous?.dataset.do,
    scroll = {};
  for (const el of app.querySelectorAll(".scroll"))
    scroll[el.className] = el.scrollTop;
  const welcome = ui.scene === "welcome";
  app.innerHTML =
    toolbar() +
    `<div class="work ${welcome ? "welcome" : ""} ${!ui.tree ? "no-tree" : ""} ${!ui.inspector ? "no-inspector" : ""} ${!ui.deck ? "no-debug" : ""} ${ui.overlay} ${ui.layoutPreset === "inspector" ? "wide-inspector" : ""}">${railView()}${welcome ? welcomeView() : explorerView() + `<div class="center">${editorView()}${debugView()}</div>` + inspectorView()}</div>` +
    statusView();
  for (const el of app.querySelectorAll(".scroll"))
    el.scrollTop = scroll[el.className] || 0;
  if (cmd && !dialog.open)
    app
      .querySelector(`[data-do="${CSS.escape(cmd)}"]`)
      ?.focus({ preventScroll: true });
  if (ui.overlay && narrow() && !dialog.open) {
    const tray = app.querySelector(
      ui.overlay === "ins-overlay" ? ".inspector" : ".explorer",
    );
    if (!tray.contains(document.activeElement))
      tray
        .querySelector("button[data-do=inspector],button[data-do=tree]")
        ?.focus();
  }
  if (ui.sourceCursor !== undefined && ui.editing && ui.tab === "source") {
    const area = document.getElementById("yaml-source");
    if (area) {
      area.focus();
      area.setSelectionRange(ui.sourceCursor, ui.sourceCursor);
      area.scrollTop =
        Math.max(
          0,
          area.value.slice(0, ui.sourceCursor).split("\n").length - 3,
        ) * 21;
    }
    delete ui.sourceCursor;
  }
}
function closeModal() {
  if (dialog.open) dialog.close();
}
function modal(title, html) {
  if (!dialog.open) focusReturn = document.activeElement?.dataset.do;
  document.getElementById("dialog-body").innerHTML =
    `<div class="titlebar"><h2 id="dialog-title">${esc(title)}</h2>${ib("close", "닫기", "close")}</div><div class="body">${html}</div>`;
  if (!dialog.open) dialog.showModal();
  dialog.querySelector("input:not([type=checkbox]),select,button")?.focus();
}
dialog.addEventListener("close", () => {
  if (focusReturn)
    app
      .querySelector(`[data-do="${CSS.escape(focusReturn)}"]`)
      ?.focus({ preventScroll: true });
});
function navigate(key) {
  closeModal();
  if (
    ui.dirty &&
    !window.confirm("현재 초안을 닫고 선택한 설계 화면을 열까요?")
  )
    return;
  if (key === ui.scene) {
    resetScene(key);
    paint();
  } else {
    authorizedRoute = true;
    location.hash = key;
  }
}
function setRoute() {
  const key = location.hash.slice(1);
  document.documentElement.style.removeProperty("--debug");
  if (key === "editor-area" && ui.scene) {
    document.getElementById("editor-area")?.focus();
    return;
  }
  if (
    ui.dirty &&
    !authorizedRoute &&
    location.hash !== currentRoute &&
    !confirm("현재 초안을 닫고 다른 설계 화면으로 이동할까요?")
  ) {
    history.pushState(null, "", currentRoute || location.pathname);
    return;
  }
  authorizedRoute = false;
  currentRoute = location.hash;
  resetScene(scenes[key] ? key : "welcome");
  paint();
  document.title = `${scenes[ui.scene]} · RuleBreak`;
}
function displayPanel(name) {
  if (narrow() && (name === "tree" || name === "inspector")) {
    const id = name === "tree" ? "tree-overlay" : "ins-overlay";
    ui.overlay = ui.overlay === id ? "" : id;
    ui[name] = true;
  } else ui[name] = !ui[name];
}
function showInspector() {
  ui.inspector = true;
  if (narrow()) ui.overlay = "ins-overlay";
}
function pick(kind, index) {
  const r = record(),
    m = editingModel();
  if (!m) return;
  ui.field = kind;
  ui.pinnedLine = null;
  ui.overlay = "";
  ui.editing = false;
  if (kind === "action") {
    ui.action = m.actions[index].id;
    ui.selected = ui.action;
    ui.tab = ui.tab === "graph" ? "graph" : "form";
  }
  if (kind === "state" || kind === "invariants") {
    ui.selected =
      kind === "state" ? Object.keys(m.state)[index] : m.invariants[index];
    ui.tab = "form";
  }
  if (kind === "contract") {
    ui.contract = index;
    ui.selected = r.contracts[index].id;
    ui.tab = "contracts";
    ui.intentDraft = ui.contractEdits?.[index] ?? null;
  }
}
function stepTo(i) {
  const f = finding();
  if (!f?.steps.length || !ui.hasResult || ui.dirty) return;
  ui.step = Math.max(0, Math.min(i, f.steps.length));
  ui.pinnedLine = null;
  if (ui.step) {
    ui.action = f.steps[ui.step - 1].action;
    ui.field = "action";
    ui.selected = ui.action;
  }
  announce(ui.step ? `${ui.step}수 ${ui.action}` : "초기 상태");
}
function stopPlay() {
  clearInterval(playback);
  ui.playing = false;
}
function rawEdit(source) {
  if (source === ui.source) return;
  clearTimeout(pendingRun);
  ui.source = source;
  ui.previous = ui.previous || ui.hasResult;
  ui.dirty = true;
  ui.transient = "";
  ui.pinnedLine = null;
  stopPlay();
}
function draftGuard() {
  // Recover text even when keyboard navigation or panel resizing precedes Apply.
  const area = document.getElementById("yaml-source");
  if (area) rawEdit(area.value);
  const effect = document.getElementById("cash-effect");
  if (
    effect &&
    currentAction()?.effects.find((e) => e.set === "cash")?.value !==
      effect.value
  )
    applyEffect(effect.value);
  const expect = document.getElementById("expect");
  if (
    expect &&
    expect.value !== String(record().contracts[ui.contract]?.expect)
  ) {
    ui.contractEdits ||= {};
    ui.contractEdits[ui.contract] = expect.value;
    ui.intentDraft = expect.value;
    ui.dirty = true;
    ui.previous ||= ui.hasResult;
  } else if (expect && ui.contractEdits) {
    delete ui.contractEdits[ui.contract];
    ui.intentDraft = null;
  }
}
function applyEffect(value) {
  const lines = ui.source.split("\n");
  // This design workbook edits one verified scalar in the captured refund model.
  if (
    !["refund", "partial", "fixed"].includes(ui.dataset) ||
    ui.action !== "cancel" ||
    !lines[63]?.trim().startsWith("value:")
  )
    return;
  lines[63] = lines[63].replace(
    /^(\s*value:\s*).*$/,
    (_line, prefix) => prefix + value,
  );
  rawEdit(lines.join("\n"));
  ui.tab = "source";
  ui.editing = !editingModel();
}
function matchCapture() {
  return Object.keys(captures).find((k) => {
    const v = captures[k];
    return (
      v.source === ui.source &&
      v.mode === ui.mode &&
      v.budget.states === ui.limit &&
      !Object.keys(ui.contractEdits ?? {}).length &&
      JSON.stringify(v.contracts) === JSON.stringify(record().contracts) &&
      JSON.stringify(v.options) === JSON.stringify(record().options)
    );
  });
}
function showRun() {
  const key = matchCapture();
  showInspector();
  if (!key) {
    ui.transient = "unknown";
    paint();
    return;
  }
  stopPlay();
  ui.transient = "waiting";
  paint();
  pendingRun = setTimeout(() => finishRun(key), 420);
}
function finishRun(key) {
  if (ui.transient !== "waiting" || key !== matchCapture()) {
    ui.transient = "";
    paint();
    return;
  }
  const wasPrevious = ui.previous;
  if (ui.hasResult) ui.prior = ui.dataset;
  ui.dataset = key;
  ui.transient = "";
  ui.hasResult = true;
  ui.dirty = false;
  ui.findIndex = 0;
  ui.inspect = "findings";
  ui.step = finding()?.step || 0;
  ui.action =
    finding()?.steps.at(-1)?.action ||
    record().contracts[0]?.action ||
    ui.action;
  ui.selected = ui.action;
  ui.field = "action";
  ui.deck = !!finding();
  ui.editing = false;
  ui.pinnedLine = null;
  ui.tab =
    key === "fixed" && wasPrevious && ui.prior === "refund"
      ? "compare"
      : key === "vip"
        ? "contracts"
        : "source";
  announce(resultName(record()));
  paint();
}
function download(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function settings() {
  const r = record();
  modal(
    "분석 설정",
    `<div class="stack"><label>분석 방식<select id="mode" class="input"><option value="B" ${ui.mode === "B" ? "selected" : ""}>설계 의도 검증 · B</option><option value="A" ${ui.mode === "A" ? "selected" : ""}>기본 규칙 분석 · A</option></select></label>
    <label>최대 상태 수<select class="input" id="limit">${[2, 12000].map((v) => `<option value="${v}" ${ui.limit === v ? "selected" : ""}>${v.toLocaleString("ko-KR")}</option>`).join("")}</select></label>
    ${facts([
      ["최대 깊이", r.budget.depth],
      ["행동 검사 한도", r.budget.transitions],
      ["시간 한도", r.budget.seconds + "초"],
    ])}
    <p class="small">이 설계에서는 캡처에 포함된 입력 조합을 재현합니다. 설정을 바꾸면 이전 결과와 구분합니다.</p>${btn("apply-settings", "설정 적용", "check", "primary")}</div>`,
  );
}
function search(query = "") {
  const m = editingModel();
  if (!m) return "";
  return (
    [
      ["action", m.actions.map((a) => a.id)],
      ["state", Object.keys(m.state)],
      ["contract", record().contracts.map((c) => c.id)],
    ]
      .flatMap(([k, items]) => items.map((v, i) => ({ k, v, i })))
      .filter((x) => x.v.toLowerCase().includes(query.toLowerCase()))
      .map(
        ({ k, v, i }) =>
          `<button data-do="pick:${k}:${i}"><code>${esc(v)}</code><small>${esc(k)}</small></button>`,
      )
      .join("") || "<p>일치하는 항목이 없습니다.</p>"
  );
}
function handle(command) {
  const [op, v, w] = command.split(":");
  if (op === "close") {
    closeModal();
    return;
  }
  if (op !== "autoplay") stopPlay();
  draftGuard();
  if (op === "home") {
    navigate("welcome");
    return;
  }
  if (op === "scenes") {
    modal(
      "설계 화면 목록",
      `<div class="menu-list">${Object.entries(scenes)
        .map(
          ([id, title]) =>
            `<button data-do="scene:${id}">${esc(title)}<small>${esc(id)}</small></button>`,
        )
        .join("")}</div>`,
    );
    return;
  }
  if (op === "scene") {
    navigate(v);
    return;
  }
  if (op === "help") {
    modal(
      "빠른 시작",
      `<div class="stack"><p>환불 예제를 열고 <strong>분석 실행</strong>을 선택하세요. 발견에서 세 번째 수의 전후 잔액과 계약식을 확인하세요.</p><p>규칙 편집에서 <code>cancel</code>의 <code>cash + 3</code>을 <code>cash + 1</code>로 바꾸고 재검증하세요.</p><p class="small">이 파일은 실제 API 응답을 이용한 독립 설계입니다. 새 입력은 로컬 제품에서 분석할 수 있습니다. 화면 목록에서 대기·오류 상태도 확인할 수 있습니다.</p>${btn("example-refund", "환불 예제 열기", "arrow", "primary")}</div>`,
    );
    return;
  }
  if (op.startsWith("example-")) {
    const name = op.slice(8);
    if (name === "empty") {
      navigate("empty");
      return;
    }
    closeModal();
    if (ui.dirty && !confirm("현재 초안을 닫고 예제를 열까요?")) return;
    history.pushState(
      null,
      "",
      `#${name === "refund" ? "author" : name === "vip" ? "normal" : "game"}`,
    );
    currentRoute = location.hash;
    resetScene(
      name === "refund" ? "author" : name === "vip" ? "normal" : "game",
    );
    ui.hasResult = false;
    ui.deck = false;
    ui.inspector = true;
    ui.tab = name === "vip" ? "contracts" : "form";
    paint();
    return;
  }
  if (op === "tree" || op === "inspector" || op === "deck") displayPanel(op);
  if (op.startsWith("focus-")) {
    const target = op.slice(6);
    if (ui.layoutPreset === target) {
      Object.assign(ui, ui.savedLayout);
      ui.layoutPreset = null;
      ui.savedLayout = null;
      document.documentElement.style.removeProperty("--debug");
    } else {
      if (!ui.layoutPreset)
        ui.savedLayout = {
          tree: ui.tree,
          inspector: ui.inspector,
          deck: ui.deck,
        };
      ui.layoutPreset = target;
      ui.tree = false;
      ui.inspector = target === "inspector";
      ui.deck = target === "replay";
      document.documentElement.style.setProperty(
        "--debug",
        target === "replay" ? "62vh" : "36vh",
      );
    }
    ui.overlay = narrow() && ui.inspector ? "ins-overlay" : "";
  }
  if (op === "settings") {
    settings();
    return;
  }
  if (op === "apply-settings") {
    const mode = document.getElementById("mode").value,
      limit = Number(document.getElementById("limit").value);
    if (mode !== ui.mode || limit !== ui.limit) {
      clearTimeout(pendingRun);
      ui.transient = "";
      ui.mode = mode;
      ui.limit = limit;
      ui.dirty = true;
      ui.previous ||= ui.hasResult;
    }
    closeModal();
  }
  if (op === "search") {
    modal(
      "모델 항목 찾기",
      `<input class="input" id="filter" aria-label="모델 항목 검색" placeholder="변수, 행동, 계약 ID 검색"><div class="menu-list spaced" id="search-rows">${search()}</div>`,
    );
    document.getElementById("filter").focus();
    return;
  }
  if (op === "fold") {
    if (ui.fold.has(v)) ui.fold.delete(v);
    else ui.fold.add(v);
  }
  if (op === "pick") {
    closeModal();
    pick(v, +w);
  }
  if (op === "tab") {
    if (v === "source" && ui.tab === "contracts" && record().contracts.length) {
      ui.field = "contract";
      ui.selected = record().contracts[ui.contract].id;
      ui.editing = false;
    }
    if (v === "form" && ui.field === "contract") {
      ui.field = "action";
      ui.action = record().contracts[ui.contract]?.action || ui.action;
      ui.selected = ui.action;
    }
    ui.tab = v;
    ui.pinnedLine = null;
    if (v === "source" && ["state", "invariants"].includes(ui.field)) {
      const node = selectedNode();
      ui.pinnedLine = node?.line;
      ui.locationLabel = node?.path.join(".");
      ui.editing = !node;
    }
  }
  if (op === "inspect") {
    ui.inspect = v;
  }
  if (op === "debug") {
    ui.debug = v;
  }
  if (op === "finding" || op === "reveal-replay") {
    if (op === "finding") ui.findIndex = Number(v);
    ui.deck = true;
    ui.debug = "replay";
    stepTo(finding()?.step ?? 0);
    ui.tab = "source";
    ui.overlay = "";
    ui.editing = false;
  }
  if (op === "line" || op === "link-rule") {
    const n =
      op === "line"
        ? Number(v)
        : actualLine() ||
          finding()?.locations.find((l) => l.side === "candidate" && l.line)
            ?.line ||
          1;
    const loc =
      finding()?.causes.find((c) => c.side === "candidate" && c.line === n) ||
      record().graph.nodes.find((node) => node.line === n);
    ui.locationLabel = loc?.path?.join(".") || "model.yaml";
    const actions = record()
      .graph.nodes.filter((node) => node.kind === "action" && node.line <= n)
      .sort((a, b) => b.line - a.line);
    if (loc?.path?.[0] === "state") {
      ui.field = "state";
      ui.selected = loc.path[1];
      ui.fold.delete("state");
    } else {
      ui.action = actions[0]?.label || ui.action;
      ui.field = "action";
      ui.selected = ui.action;
    }
    ui.tab = "source";
    ui.editing = false;
    ui.pinnedLine = n;
    ui.overlay = "";
  }
  if (op === "step") {
    stepTo(Number(v));
  }
  if (op === "autoplay") {
    if (ui.playing) stopPlay();
    else if (finding()?.steps.length) {
      if (ui.step >= finding().steps.length) stepTo(0);
      ui.playing = true;
      playback = setInterval(() => {
        stepTo(ui.step + 1);
        if (ui.step >= finding().steps.length) stopPlay();
        paint();
      }, 1000);
    }
  }
  if (op === "edit-source") {
    ui.tab = "source";
    ui.editing = true;
    ui.sourceCursor =
      ui.source
        .split("\n")
        .slice(0, (ui.pinnedLine || actualLine() || activeLine()) - 1)
        .join("\n").length + 1;
  }
  if (op === "apply-source") {
    ui.transient = editingModel() ? "" : ui.source.trim() ? "unknown" : "empty";
    ui.editing = !editingModel();
    announce("원문을 보관했습니다.");
  }
  if (op === "apply-effect") {
    ui.previous = ui.hasResult || ui.previous;
    announce("효과 수식을 반영했습니다.");
  }
  if (op === "apply-contract") {
    announce("계약 초안을 보관했습니다.");
  }
  if (op === "import") {
    const picker = document.createElement("input");
    picker.type = "file";
    picker.accept = ".yaml,.yml,.json";
    picker.onchange = async () => {
      if (!picker.files[0]) return;
      try {
        rawEdit(await picker.files[0].text());
        ui.editing = true;
        ui.transient = "";
        paint();
      } catch {
        announce("파일을 읽지 못했습니다.");
      }
    };
    picker.click();
    return;
  }
  if (op === "previous") {
    const old = captures[ui.dirty ? ui.dataset : ui.prior || ui.dataset],
      f = old.findings[0];
    modal(
      "이전 실행 · 읽기 전용",
      `<div class="stack"><h3>${esc(resultName(old))}</h3>${facts([
        ["원문 지문", old.sourceHash.slice(0, 16)],
        ["입력 조건", old.contractHash.slice(0, 16)],
        ["탐색 범위", old.extent],
        ["발견", f?.title || "미발견"],
        ["반례", f?.steps.map((s) => s.action).join(" → ") || "없음"],
      ])}<div class="boxed" style="padding:12px"><pre style="white-space:pre-wrap">${esc(
        old.source
          .split("\n")
          .slice(
            Math.max(0, (f?.causes[0]?.line || 3) - 3),
            (f?.causes[0]?.line || 3) + 1,
          )
          .join("\n"),
      )}</pre></div>${btn("export-prior", "이 실행의 표시용 캡처 저장", "download")}</div>`,
    );
    return;
  }
  if (op === "export-prior") {
    download(
      "rulebreak-previous-capture.json",
      JSON.stringify(
        captures[ui.dirty ? ui.dataset : ui.prior || ui.dataset],
        null,
        2,
      ),
      "application/json",
    );
    return;
  }
  if (op === "run") {
    showRun();
    return;
  }
  if (op === "stop-wait") {
    clearTimeout(pendingRun);
    ui.transient = "";
    announce("브라우저 응답 대기를 해제했습니다.");
  }
  if (op === "finish-wait") {
    finishRun("refund");
    return;
  }
  if (op === "retry") {
    ui.transient = "";
    announce("복구 후 설계 화면");
  }
  if (op === "export") {
    download(
      "rulebreak-design-capture.json",
      JSON.stringify(record(), null, 2),
      "application/json",
    );
    return;
  }
  if (op === "export-source") {
    download("model.yaml", ui.source, "application/yaml");
    return;
  }
  paint();
}
document.addEventListener("click", (e) => {
  if (e.target.closest(".skip")) {
    e.preventDefault();
    document.getElementById("editor-area")?.focus();
    return;
  }
  const control = e.target.closest("[data-do]");
  if (control && !control.disabled) handle(control.dataset.do);
});
document.addEventListener("input", (e) => {
  if (e.target.id === "filter")
    document.getElementById("search-rows").innerHTML = search(e.target.value);
  if (["yaml-source", "expect", "cash-effect"].includes(e.target.id)) {
    if (e.target.id === "yaml-source") rawEdit(e.target.value);
    else {
      ui.dirty = true;
      ui.previous ||= ui.hasResult;
      clearTimeout(pendingRun);
      ui.transient = "";
      stopPlay();
    }
    app.querySelector(".ins-scroll").innerHTML = inspectorContent();
    app.querySelector(".statusbar").outerHTML = statusView();
    const run = app.querySelector('[data-do="run"]');
    if (run) run.disabled = !ui.source.trim();
    if (ui.hasResult) {
      app.querySelector(".debug-body").innerHTML =
        "<p class='empty'>현재 입력에 재생할 반례가 없습니다.</p>";
      const ex = app.querySelector('[data-do="export"]');
      if (ex) ex.disabled = true;
    }
  }
});
document.addEventListener("change", (e) => {
  if (e.target.id === "all-values") {
    ui.allValues = e.target.checked;
    paint();
    document.getElementById("all-values")?.focus();
  }
  if (e.target.id === "contract-id") {
    draftGuard();
    ui.contract = Number(e.target.value);
    ui.intentDraft = ui.contractEdits?.[ui.contract] ?? null;
    paint();
  }
});
function resizePanel(key, size) {
  const limits = {
    debug: [170, innerHeight * 0.64],
    explorer: [145, Math.min(380, innerWidth * 0.23)],
    inspector: [260, Math.min(550, innerWidth * 0.35)],
  };
  const [min, max] = limits[key];
  document.documentElement.style.setProperty(
    "--" + key,
    Math.round(Math.min(max, Math.max(min, size))) + "px",
  );
}
document.addEventListener("pointerdown", (e) => {
  const bar = e.target.closest("[data-split]");
  if (!bar) return;
  const key = bar.dataset.split,
    rect = bar.parentElement.getBoundingClientRect(),
    start = key === "debug" ? e.clientY : e.clientX;
  const from = key === "debug" ? rect.height : rect.width,
    factor = key === "explorer" ? 1 : -1;
  bar.setPointerCapture(e.pointerId);
  bar.onpointermove = (ev) =>
    resizePanel(
      key,
      from + ((key === "debug" ? ev.clientY : ev.clientX) - start) * factor,
    );
  bar.onpointerup = bar.onpointercancel = () => {
    bar.onpointermove = null;
  };
});
document.addEventListener("keydown", (e) => {
  if (!dialog.open && ui.overlay && narrow()) {
    const panel = ui.overlay === "ins-overlay" ? "inspector" : "explorer";
    const closer = panel === "inspector" ? "inspector" : "tree";
    if (e.key === "Escape") {
      ui.overlay = "";
      paint();
      app.querySelector(`.rail [data-do="${closer}"]`)?.focus();
      return;
    }
    if (e.key === "Tab") {
      const nodes = Array.from(
        app.querySelectorAll(
          `.${panel} :is(button:not(:disabled),input,select,[tabindex="0"])`,
        ),
      ).filter((el) => el.offsetWidth);
      if (
        nodes.length &&
        ((e.shiftKey && e.target === nodes[0]) ||
          (!e.shiftKey && e.target === nodes.at(-1)))
      ) {
        e.preventDefault();
        nodes[e.shiftKey ? nodes.length - 1 : 0].focus();
      }
    }
  }
  const key = e.target.dataset?.split;
  if (
    !key ||
    !["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)
  )
    return;
  e.preventDefault();
  const rect = e.target.parentElement.getBoundingClientRect(),
    d = ["ArrowRight", "ArrowDown"].includes(e.key) ? 16 : -16;
  resizePanel(
    key,
    (key === "debug" ? rect.height : rect.width) +
      d * (key === "explorer" ? 1 : -1),
  );
});
window.addEventListener("beforeunload", (e) => {
  if (ui.dirty) {
    e.preventDefault();
    e.returnValue = "";
  }
});
window.addEventListener("hashchange", setRoute);
setRoute();
