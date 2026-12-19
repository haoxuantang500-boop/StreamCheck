"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const archive = $("archive");
  const paths = {
    menu: "M3 6h18M3 12h18M3 18h18",
    x: "M6 6l12 12M18 6 6 18",
    book: "M12 6q-4-3-10-1v14q5-2 10 1 5-3 10-1V5q-6-2-10 1v14",
    upload: "M12 16V3M7 8l5-5 5 5M4 14v5q0 2 2 2h12q2 0 2-2v-5",
    download: "M12 3v13M7 11l5 5 5-5M4 16v3q0 2 2 2h12q2 0 2-2v-3",
    search: "M17 17l4 4M19 10.5a8.5 8.5 0 1 1-17 0 8.5 8.5 0 0 1 17 0",
    sliders:
      "M3 7h3m5 0h10M3 17h10m5 0h3M11 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0m7 10a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0",
    chevronDown: "m6 9 6 6 6-6",
    right: "m9 6 6 6-6 6",
    chevronLeft: "m15 6-6 6 6 6",
    package: "m12 2 9 5v10l-9 5-9-5V7zm0 20V12L3 7m9 5 9-5M7.5 4.5l9 5",
    braces:
      "M9 3H7a2 2 0 0 0-2 2v4q0 3-3 3 3 0 3 3v4a2 2 0 0 0 2 2h2M15 3h2a2 2 0 0 1 2 2v4q0 3 3 3-3 0-3 3v4a2 2 0 0 1-2 2h-2",
    monitor: "M3 4h18v13H3zM8 21h8m-4-4v4",
    activity: "M2 12h5l3-9 4 18 3-9h5",
    back: "M6 5v14M18 5 8 12l10 7z",
    next: "M18 5v14M6 5l10 7-10 7z",
    play: "M7 4.5 19 12 7 19.5z",
    pause: "M7 5h3v14H7zM14 5h3v14h-3z",
    expand: "M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5",
    columns: "M5 4h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V6q0-2 2-2m7 0v16",
    list: "M8 6h13M8 12h13M8 18h13M3 6h.5M3 12h.5M3 18h.5",
    code: "M7 7l-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
    info: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 11v5m0-9v.3",
    alert: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 7.5V13m0 3.5v.1",
    check: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M8 12l3 3 5-6",
    fail: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9l6 6m0-6-6 6",
    lock: "M6 10h12q2 0 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2m1 0V7a5 5 0 0 1 10 0v3m-5 4v3",
    external: "M14 3h7v7m0-7-11 11M10 5H5q-2 0-2 2v12q0 2 2 2h12q2 0 2-2v-5",
    branch:
      "M6 8v8m12-8v2q0 3-4 3h-4q-4 0-4 4M9 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0m12 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0M9 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
    stack: "m2 7 10-5 10 5-10 5zm0 5 10 5 10-5M2 17l10 5 10-5",
    file: "M13 3H6q-2 0-2 2v14q0 2 2 2h12q2 0 2-2V10zm0 0v7h7M8 14h8M8 17h5",
    flask: "M8 3h8m-6 0v7L4 19q-1 2 2 2h12q3 0 2-2l-6-9V3M7 15h10",
    arrow: "M4 12h16m-6-6 6 6-6 6",
    copy: "M9 9h12v12H9zM5 15H3V3h12v2",
    edit: "m4 15 12-12 5 5-12 12-6 1zm9-9 5 5",
    target: "M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M12 2v4m0 12v4M2 12h4m12 0h4M12 12h.1",
    grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    reset: "M3 11a9 9 0 1 1 2 7M3 5v6h6",
  };
  const ico = (name) =>
    '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true" fill="' +
    (["play", "pause", "back", "next"].includes(name) ? "currentColor" : "none") +
    '" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="' +
    paths[name] +
    '"/></svg>';
  document
    .querySelectorAll("[data-icon]")
    .forEach((el) => el.insertAdjacentHTML("afterbegin", ico(el.dataset.icon)));
  const esc = (s) =>
    String(s ?? "").replace(
      /[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
    );
  const pretty = (value) => JSON.stringify(value, null, 2);
  const pad = (n) => String(n).padStart(2, "0");
  const key = (c) => c.choice + ":" + c.index;
  const label = (c) => (c.choice ? c.choice + "·" : "") + "#" + c.index;
  const names = {
    "openai-chat": "OpenAI Chat",
    "openai-responses": "OpenAI Responses",
    anthropic: "Claude Messages",
    ollama: "Ollama",
    json: "工具调用 JSON",
    mistral: "Mistral",
    hermes: "Hermes",
  };
  const categories = { local: "本次导入", recorded: "解析器实测", fixture: "协议样例", simulation: "故障模拟" };
  const oracle = {
    explicit: "独立基准",
    batch: "完整输入解析",
    "adapter-batch": "解析器非流式输出",
    "wire-replay": "整段回放",
    "final-output": "结束事件快照",
    none: "无有效基准",
  };
  const stages = {
    model: "模型输出",
    decode: "字符解码",
    framing: "事件分帧",
    assembly: "增量归并",
    protocol: "协议",
    arguments: "参数解析",
    comparison: "调用对比",
  };
  const reasons = {
    MISSING_CALL: "调用缺失",
    EXTRA_CALL: "调用多出",
    INVALID_ARGUMENTS: "参数无效",
    MISSING_ARGUMENTS: "参数缺失",
    MERGED_CALL: "调用误合并",
    POSSIBLE_MERGE: "疑似误合并",
    INDEX_GAP: "索引不连续",
    ARGUMENT_TYPE: "类型不一致",
    SNAPSHOT_MISMATCH: "快照不一致",
    ARGUMENT_VALUE: "参数不一致",
    INVALID_UTF8: "编码异常",
    INVALID_FRAME: "帧异常",
    MISSING_TERMINATOR: "流中断",
    MISSING_INDEX: "索引缺失",
    MISSING_NAME: "函数名缺失",
    ID_CONFLICT: "ID 冲突",
    INCOMPLETE_FRAME: "帧不完整",
  };
  const data = {
    entries: [],
    filter: "all",
    collapsed: new Set(),
    selected: null,
    current: 1,
    tab: "compare",
    expanded: new Set(),
    bytes: null,
    timer: 0,
    hover: -1,
    groups: [],
    imported: 0,
  };
  const r = () => data.selected.report;
  const c = () => data.selected.case;
  const isWire = () => ["sse", "ndjson"].includes(r().format);
  const category = (e) =>
    e.local ? "local" : e.case.recording ? "recorded" : e.case.parser !== "native" ? "simulation" : "fixture";
  const sourceLabel = (e) =>
    e.case.recording
      ? e.report.engine.split(" · ")[0]
      : (names[e.report.protocol] || e.report.format) +
        (["sse", "ndjson"].includes(e.report.format) ? " · " + e.report.format.toUpperCase() : " · JSON");
  const specLabel = (spec) => {
    const [mode, n, seed] = spec.split(":");
    return (
      {
        full: "完整输入",
        char: "单字符",
        chars: n === "1" ? "单字符" : n + " 字符 / 块",
        bytes: n + " 字节 / 块",
        random: "随机 1–" + n + " B · 种子 " + seed,
        cuts: "指定字节切点",
      }[mode] || spec
    );
  };
  const button = (id, text, icon, cls = "btn") =>
    '<button type="button" class="' +
    cls +
    '" id="' +
    id +
    '">' +
    (icon ? ico(icon) : "") +
    esc(text) +
    "</button>";
  const on = (id, fn) => {
    if ($(id)) $(id).onclick = fn;
  };
  let toastTimer;
  function toast(message) {
    $("toast").textContent = message;
    $("toast").hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => ($("toast").hidden = true), 3500);
  }
  function jsonColor(value) {
    const text = JSON.stringify(value);
    if (text === undefined) return "";
    let out = "",
      last = 0;
    const pattern = /"(?:\\.|[^"\\])*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false|null/g;
    for (const m of text.matchAll(pattern)) {
      const end = m.index + m[0].length;
      const color = m[0][0] === '"' ? (text[end] === ":" ? "key" : "string") : "number";
      out +=
        esc(text.slice(last, m.index)).replaceAll(":", ": ").replaceAll(",", ", ") +
        '<span class="json-' +
        color +
        '">' +
        esc(m[0]) +
        "</span>";
      last = end;
    }
    return out + esc(text.slice(last));
  }
  function renderSide() {
    const text = $("search").value.trim().toLowerCase();
    const matches = data.entries.filter((e) =>
      [
        e.case.name,
        e.report.engine,
        e.report.protocol,
        e.report.format,
        e.report.version,
        e.case.notes,
        e.id,
        ...e.report.findings.map((f) => f.code),
      ]
        .join(" ")
        .toLowerCase()
        .includes(text),
    );
    $("total").textContent = data.entries.length;
    const failed = matches.filter((e) => !e.report.ok).length;
    const filters = [
      ["all", "全部", matches.length],
      ["failed", "异常", failed],
      ["pass", "通过", matches.length - failed],
    ];
    $("filters").innerHTML = filters
      .map(
        ([id, name, count]) =>
          '<button class="' +
          (id === data.filter ? "selected" : "") +
          '" data-filter="' +
          id +
          '" aria-pressed="' +
          (id === data.filter) +
          '">' +
          name +
          "<span>" +
          count +
          "</span></button>",
      )
      .join("");
    const visible = matches.filter((e) => data.filter === "all" || e.report.ok === (data.filter === "pass"));
    let grouped = "";
    for (const [cat, title] of Object.entries(categories)) {
      const items = visible.filter((e) => category(e) === cat);
      if (!items.length) continue;
      const open = text || !data.collapsed.has(cat);
      grouped +=
        '<section class="group"><button class="group-title" aria-expanded="' +
        Boolean(open) +
        '" data-group="' +
        cat +
        '">' +
        ico("chevronDown") +
        title +
        "<small>" +
        items.length +
        "</small></button>";
      if (open) {
        grouped += items
          .map((e) => {
            const active = data.selected === e;
            const glyph = { recorded: "stack", local: "file", simulation: "flask", fixture: "braces" }[cat];
            return (
              '<button data-entry="' +
              esc(e.id) +
              '" aria-current="' +
              active +
              '" class="case-item ' +
              (active ? "active" : "") +
              '">' +
              ico(glyph) +
              '<span class="case-text"><strong>' +
              esc(e.case.name) +
              "</strong><small>" +
              esc(sourceLabel(e)) +
              '</small></span><span title="' +
              (e.report.ok ? "通过" : "异常") +
              '" class="status-dot ' +
              (e.report.ok ? "" : "failed") +
              '"></span></button>'
            );
          })
          .join("");
      }
      grouped += "</section>";
    }
    $("cases").innerHTML = grouped || '<div class="empty">没有匹配的案例</div>';
  }
  function updateTitle() {
    const report = r(),
      entry = data.selected;
    document.title = report.name + " · StreamCheck";
    $("name").textContent = report.name;
    const first = report.findings[0];
    $("badge").className = "badge" + (report.ok ? "" : " failed");
    $("badge").innerHTML =
      ico(report.ok ? "check" : "alert") + (report.ok ? "检查通过" : reasons[first.code] || "发现异常");
    const sep = '<span class="sep"></span>';
    let parts = [];
    if (c().recording) {
      parts.push(
        "<span>" +
          ico("branch") +
          esc(report.engine) +
          '</span><span class="mono">' +
          esc(report.version) +
          "</span>",
      );
    } else {
      parts.push("<span>" + ico("branch") + esc(names[report.protocol] || report.format) + "</span>");
      parts.push(esc(report.format.toUpperCase()));
      if (category(entry) === "simulation" || c().parser !== "native") parts.push("故障模拟");
    }
    const url = c().source?.url;
    const issue =
      typeof url === "string" && url.match(/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/issues\/(\d+)$/);
    if (issue)
      parts.push(
        '<a href="' +
          esc(url) +
          '" target="_blank" rel="noopener noreferrer">#' +
          issue[1] +
          ico("external") +
          "</a>",
      );
    const peers = data.entries.filter(
      (e) =>
        e !== entry &&
        e.report.sha256 === report.sha256 &&
        e.report.format === report.format &&
        report.expected &&
        JSON.stringify(e.report.expected) === JSON.stringify(report.expected),
    );
    if (peers.length) parts.push(button("peers", "查看对照", "columns", "text-link teal"));
    $("meta").innerHTML = parts.join(sep);
    on("peers", () => peersDialog([entry, ...peers]));
    $("spec").innerHTML =
      (c().recording ? ico("lock") : "") + esc(specLabel(report.strategy)) + " · " + report.bytes + " B";
    $("spec").title = c().recording ? "固定实测切点。可在回放设置中切换为内置解析器。" : report.strategy;
    $("origin").textContent =
      (c().recording ? "实测记录" : c().parser !== "native" ? "故障模拟" : "内置解析器") +
      "  ·  " +
      (oracle[report.oracle] || report.oracle) +
      "  ·  UTF-8" +
      (c().reproduction?.ignore_ids ? "  ·  忽略跨请求 ID" : "") +
      (c().reproduction?.require_baseline ? "  ·  要求比较基准" : "");
    $("eventNum").textContent = report.event_count;
  }
  function choose(entry, options = {}) {
    if (!entry) return;
    stop();
    data.selected = entry;
    data.focusRange = null;
    data.current = r().chunks;
    data.tab = options.tab || "compare";
    data.expanded.clear();
    data.bytes = c().input_b64
      ? Uint8Array.from(atob(c().input_b64), (s) => s.charCodeAt(0))
      : new TextEncoder().encode(c().input);
    data.eventMap = new Map();
    for (const ev of r().events) {
      if (!data.eventMap.has(ev.chunk)) data.eventMap.set(ev.chunk, []);
      data.eventMap.get(ev.chunk).push(ev);
    }
    data.issueMap = new Map(r().findings.map((f) => [f.chunk, f]));
    document.body.classList.remove("open-side");
    $("loading").hidden = true;
    $("workspace").hidden = false;
    $("main").scrollTop = 0;
    renderSide();
    updateTitle();
    drawChart();
    showFrame();
  }
  function offsets(n) {
    const start = n > 1 ? r().ends[n - 2] : 0,
      end = r().ends[n - 1];
    return [start, end];
  }
  const hex = (bytes) => Array.from(bytes, (x) => x.toString(16).padStart(2, "0")).join(" ");
  function fragment(n, full = false) {
    const [start, end] = offsets(n);
    const bytes = data.bytes.subarray(start, full ? end : Math.min(start + 96, end));
    try {
      return (
        new TextDecoder("utf-8", { fatal: true })
          .decode(bytes)
          .replaceAll("\n", "↵")
          .replaceAll("\r", "␍")
          .replaceAll("\t", "⇥") + (!full && end - start > 96 ? "…" : "")
      );
    } catch {
      return "0x " + hex(bytes) + (!full && end - start > 96 ? " …" : "");
    }
  }
  function drawChart() {
    if (!data.selected) return;
    const total = r().chunks,
      width = $("chart").clientWidth;
    if (!width) return;
    const count = Math.min(total, Math.max(1, Math.floor(width / 6)));
    const group = (n) => Math.min(count - 1, Math.floor(((n - 1) * count) / total));
    data.groups = Array.from({ length: count }, (_, i) => {
      const a = Math.ceil((i * total) / count) + 1,
        b = Math.ceil(((i + 1) * total) / count);
      const bytes = r().ends[b - 1] - (a === 1 ? 0 : r().ends[a - 2]);
      return { a, b, bytes, kind: "" };
    });
    const markers = [];
    for (const e of r().events) {
      if (e.kind === "call" || e.kind === "delta") {
        const g = group(e.chunk);
        data.groups[g].kind = "output";
        if (e.name) markers.push({ g, text: e.name });
        else if (e.arguments && e.arguments.length > 1) markers.push({ g, text: "参数增量" });
      }
    }
    for (const finding of r().findings) {
      const g = group(finding.chunk);
      data.groups[g].kind = "bad";
    }
    const peak = Math.max(...data.groups.map((g) => g.bytes));
    $("bars").style.setProperty("--gap", Math.min(4, (width / count) * 0.11) + "px");
    $("bars").innerHTML = data.groups
      .map(
        (g) =>
          '<div class="bar ' +
          g.kind +
          '" style="--bar-height:' +
          (27 + (61 * g.bytes) / peak) +
          '%"><span class="unit"></span></div>',
      )
      .join("");
    const x = (i) => ((i + 0.5) * 100) / count;
    const placed = [],
      labels = [];
    function tag(g, text, failed) {
      const w = Math.min(
        140,
        20 + Array.from(text.slice(0, 20)).reduce((sum, ch) => sum + (ch.charCodeAt(0) > 127 ? 12 : 7), 0),
      );
      const left = Math.max(0, Math.min(width - w, (x(g) * width) / 100 - w / 2));
      if (placed.some(([l, h]) => left + w + 12 > l && left < h + 12) || placed.length >= 4) return;
      placed.push([left, left + w]);
      labels.push(
        '<span class="marker' +
          (failed ? " last" : "") +
          '" style="left:' +
          left +
          "px;max-width:" +
          w +
          'px">' +
          esc(text) +
          "</span>",
      );
    }
    if (r().findings.length) {
      const first = r().findings[0];
      tag(group(first.chunk), "#" + first.chunk + " " + (reasons[first.code] || "异常"), true);
    }
    if (total > 2) for (const m of markers) tag(m.g, m.text, false);
    $("markers").innerHTML = labels.join("");
    const tickCount = Math.max(2, Math.min(10, Math.floor(width / 90)));
    const step =
      [
        1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 25000, 50000, 100000, 250000, 500000,
        1000000,
      ].find((n) => n >= total / tickCount) || total;
    const ticks = [1];
    for (let n = step; n < total; n += step) {
      if (((n - 1) * width) / total > 38 && ((total - n) * width) / total > 46) ticks.push(n);
    }
    if (total > 1) ticks.push(total);
    $("ticks").innerHTML = ticks
      .map(
        (n) =>
          '<span class="tick" data-n="' +
          n +
          '" style="left:' +
          Math.max(9, Math.min(width - (String(n).length * 4 + 3), (x(group(n)) * width) / 100)) +
          'px">' +
          pad(n) +
          "</span>",
      )
      .join("");
    $("chart").setAttribute("aria-valuemax", total);
    refreshChart();
  }
  function refreshChart() {
    const n = data.current;
    $("chart").setAttribute("aria-valuenow", n);
    $("chart").setAttribute("aria-valuetext", "第 " + n + " 块，共 " + r().chunks + " 块");
    Array.from($("bars").children).forEach((el, i) => {
      const g = data.groups[i];
      el.classList.toggle("active", g.a <= n && n <= g.b);
      el.classList.toggle("future", g.a > n);
    });
    document
      .querySelectorAll(".tick")
      .forEach((el) => el.classList.toggle("current", Number(el.dataset.n) === n));
  }

  function codeBlock(title, text) {
    return (
      '<div class="code-area"><div class="code-label">' +
      esc(title) +
      "</div><pre>" +
      esc(text) +
      "</pre></div>"
    );
  }
  function compareView() {
    const report = r(),
      atEnd = data.current === report.chunks,
      baseline = report.expected || [];
    const exp = new Map(baseline.map((call) => [key(call), call]));
    const got = new Map(
      report.actual.filter((call) => call.first_chunk <= data.current).map((call) => [key(call), call]),
    );
    const keys = new Set([...exp.keys(), ...got.keys()]);
    const oracleLabel =
      { "wire-replay": "整段回放", "final-output": "最终快照", none: "未提供基准", explicit: "独立基准" }[
        report.oracle
      ] || "非流式基准";
    if (!keys.size)
      return '<div class="empty">' + (atEnd ? "本次回放没有可展示的工具调用" : "等待调用增量…") + "</div>";
    let html =
      '<div class="compare-grid compare-head"><span>工具调用</span><span>' +
      oracleLabel +
      ' <b class="number">' +
      (report.expected ? exp.size : "–") +
      '</b></span><span>流式结果 <b class="number">' +
      got.size +
      "</b></span><span>状态</span><span></span></div>";
    for (const k of keys) {
      const before = exp.get(k),
        after = got.get(k),
        call = before || after;
      const errors = report.findings.filter((f) => key(f) === k && f.chunk <= data.current);
      const done = after && after.last_chunk <= data.current;
      const lost = !after && (atEnd || errors.some((f) => f.code === "MISSING_CALL"));
      const changed = errors.length > 0 || lost || (!before && report.expected && done);
      const pending = !atEnd && !done && !lost;
      const state = pending
        ? after
          ? "接收中"
          : "等待"
        : lost
          ? "缺失"
          : !before && report.expected
            ? "多出"
            : changed
              ? after?.arguments === null
                ? "无效"
                : "差异"
              : report.expected
                ? "一致"
                : "已接收";
      const open = data.expanded.has(k);
      const received = !after
        ? '<span class="' +
          (lost ? "unreceived" : "waiting") +
          '">' +
          (lost ? "未收到调用" : "等待增量") +
          "</span>"
        : !done
          ? '<span class="waiting">正在拼接…</span>'
          : after.arguments === null
            ? '<code class="invalid">' + esc(after.raw || "∅") + "</code>"
            : "<code>" + jsonColor(after.arguments) + "</code>";
      html +=
        '<button class="compare-grid call-row ' +
        (changed ? "different" : "") +
        '" data-row="' +
        k +
        '" aria-expanded="' +
        open +
        '">' +
        '<span class="index"><span>' +
        label(call) +
        '</span><strong title="' +
        esc(call.name) +
        '">' +
        esc(call.name || "未命名") +
        "</strong></span>" +
        '<span class="arg" data-label="' +
        oracleLabel +
        '"><code>' +
        (before ? jsonColor(before.arguments) : "—") +
        "</code></span>" +
        '<span class="arg" data-label="流式结果">' +
        received +
        "</span>" +
        '<span class="status ' +
        (pending ? "waiting" : changed ? "failed" : "") +
        '">' +
        ico(pending ? "activity" : changed ? "fail" : "check") +
        state +
        "</span>" +
        ico("right") +
        "</button>";
      if (open) {
        const raw = done
          ? pretty({ name: after.name, id: after.id, arguments: after.arguments }) +
            (after.arguments === null ? "\n\n原始参数\n" + after.raw : "")
          : after
            ? report.events
                .filter((e) => key(e) === k && e.chunk <= data.current && ["call", "delta"].includes(e.kind))
                .map((e) => "#" + e.chunk + "  " + e.detail)
                .join("\n")
            : "—";
        html +=
          '<div class="expand-row">' +
          codeBlock(
            oracleLabel,
            before ? pretty({ name: before.name, id: before.id, arguments: before.arguments }) : "—",
          ) +
          codeBlock(
            done
              ? "流式结果 · #" +
                  after.first_chunk +
                  " 至 #" +
                  after.last_chunk +
                  " · " +
                  after.deltas +
                  " 次输出"
              : "流式结果",
            raw,
          ) +
          "</div>";
      }
    }
    return html;
  }
  function eventView() {
    const events = r().events;
    if (!events.length) return '<div class="empty">没有收到工具调用增量或结束事件</div>';
    return (
      '<div class="events">' +
      events
        .map(
          (e) =>
            '<button class="event ' +
            (e.chunk === data.current ? "active" : e.chunk > data.current ? "future" : "") +
            '" data-jump="' +
            e.chunk +
            '">' +
            '<span class="mono">#' +
            pad(e.chunk) +
            '</span><span class="event-type">' +
            esc(e.kind) +
            "</span>" +
            '<span class="mono">' +
            (e.index != null ? label(e) : "") +
            "</span><code>" +
            esc(e.detail) +
            "</code>" +
            ico("right") +
            "</button>",
        )
        .join("") +
      (r().event_count > events.length
        ? '<p class="notice">仅展示前 ' + events.length + " 条事件。诊断使用完整输入。</p>"
        : "") +
      "</div>"
    );
  }
  function sourceView() {
    let [start, end] = data.focusRange || offsets(data.current);
    const bytes = data.bytes;
    while (start > 0 && (bytes[start] & 192) === 128) start--;
    while (end < bytes.length && (bytes[end] & 192) === 128) end++;
    const decode = (b) => new TextDecoder().decode(b);
    return (
      '<div class="source-view"><pre>' +
      esc(decode(bytes.subarray(0, start))) +
      "<mark>" +
      esc(decode(bytes.subarray(start, end))) +
      "</mark>" +
      esc(decode(bytes.subarray(end))) +
      "</pre></div>"
    );
  }
  function renderDetail() {
    const view = data.tab;
    document.querySelectorAll("[data-tab]").forEach((el) => {
      el.setAttribute("aria-selected", el.dataset.tab === view);
      el.tabIndex = el.dataset.tab === view ? 0 : -1;
    });
    $("detail").setAttribute("aria-labelledby", "tab-" + view);
    const oldScroll = $("detail").firstElementChild?.scrollTop || 0;
    $("tabAction").innerHTML =
      view === "source"
        ? button("copy", "复制", "copy", "text-link")
        : view === "events"
          ? button("follow", "当前分块", "target", "text-link")
          : hasExperiment()
            ? button("experiment", "分块实测", "grid", "text-link teal")
            : !archive
              ? button("matrix", "分块测试", "grid", "text-link teal")
              : "";
    $("detail").innerHTML = view === "source" ? sourceView() : view === "events" ? eventView() : compareView();
    if (oldScroll && $("detail").firstElementChild) $("detail").firstElementChild.scrollTop = oldScroll;
    if (view === "source") {
      const el = $("detail").querySelector("mark");
      if (el)
        $("detail").firstElementChild.scrollTop = el.offsetTop - $("detail").firstElementChild.offsetTop - 80;
    }
    if (view === "events" && data.timer) focusEvent();
    on("copy", async () => {
      try {
        await navigator.clipboard.writeText(c().input ?? c().input_b64);
        toast(c().input_b64 ? "已复制 Base64 数据" : "已复制原始输入");
      } catch {
        toast("浏览器阻止了自动复制，可直接选中文本复制");
      }
    });
    on("matrix", matrixDialog);
    on("experiment", experimentDialog);
    on("follow", focusEvent);
  }
  function focusEvent() {
    const box = $("detail").querySelector(".events");
    if (!box) return;
    const rows = Array.from(box.children);
    const item =
      rows.find((el) => el.classList.contains("active")) ||
      rows.find((el) => el.classList.contains("future")) ||
      rows.at(-1);
    if (item) box.scrollTop = item.offsetTop - box.offsetTop - box.clientHeight / 2 + 22;
  }
  function diagnosis() {
    const report = r();
    const final = data.current === report.chunks;
    const issues = report.findings.filter((f) => f.chunk <= data.current);
    if (!issues.length) {
      let text = final ? "流式结果与基准一致" : "正在接收模型输出",
        copy = final
          ? "调用数量、函数名和 JSON 参数均匹配。"
          : "已回放 " + data.current + " / " + report.chunks + " 块。未结束的调用仍在等待后续增量。";
      const wireOnly = report.oracle === "wire-replay";
      if (final && wireOnly) {
        text = "分块前后结果一致";
        copy = "仅检查同一份记录的分块一致性。请导入独立的非流式结果，以识别上游漏发的调用。";
      }
      return (
        '<div class="diagnosis ' +
        (final && !wireOnly ? "good" : "neutral") +
        '">' +
        ico(final && !wireOnly ? "check" : "info") +
        '<div class="diag-copy"><div class="diag-title"><strong>' +
        text +
        "</strong></div><p>" +
        copy +
        "</p></div></div>"
      );
    }
    return (
      issues
        .map((f) => {
          let title = f.message,
            copy = "";
          const ref = report.expected?.find((item) => key(item) === key(f));
          if (f.code === "MISSING_CALL" && ref) {
            const arg = Object.values(ref.arguments).find((x) => typeof x === "string" && x.length < 32);
            title = "第 " + (f.index + 1) + " 个工具调用缺失" + (arg ? " · " + arg : "");
            if (f.source_chunk && f.evidence === "eof")
              copy =
                "原始输入中的调用在第 " +
                f.source_chunk +
                " 块闭合。到第 " +
                f.chunk +
                " 块流结束时，仍未收到对应的增量。";
            else if (f.evidence === "discard") copy = "第 " + f.chunk + " 块中，模拟解析器未单独输出这次调用。";
            else
              copy =
                "基准包含 " + ref.name + " " + JSON.stringify(ref.arguments) + "，流式记录中未找到对应调用。";
          } else if (f.code === "INVALID_ARGUMENTS") {
            title = "工具参数不是有效的 JSON";
            copy =
              "最后一次参数输出在第 " +
              f.chunk +
              " 块。实际参数为 " +
              JSON.stringify(f.actual) +
              "。" +
              f.message;
          } else if (f.expected !== undefined || f.actual !== undefined) {
            copy = "预期 " + (f.expected ?? "—") + "，实际 " + (f.actual ?? "—") + "。";
          } else {
            copy = (stages[f.stage] || f.stage) + " · 第 " + f.chunk + " 块，已读取 " + f.end + " 个字节。";
          }
          const origin =
            Number.isInteger(f.source_start) && f.source_end > f.source_start
              ? '<button class="original-call" data-origin="' +
                f.source_start +
                "," +
                f.source_end +
                '">查看原调用' +
                ico("arrow") +
                "</button>"
              : "";
          return (
            '<div class="diagnosis">' +
            ico("alert") +
            '<div class="diag-copy"><div class="diag-title"><strong>' +
            esc(title) +
            "</strong><code>" +
            esc(f.code) +
            "</code></div><p>" +
            esc(copy) +
            origin +
            '</p></div><button class="diag-jump" data-jump="' +
            f.chunk +
            '" data-diagnostic="true">' +
            ico("target") +
            "定位 #" +
            f.chunk +
            "</button></div>"
          );
        })
        .join("") +
      (report.issues > report.findings.length
        ? '<p class="hint">只展示前 ' + report.findings.length + " 项诊断。</p>"
        : "")
    );
  }
  function showFrame() {
    const n = data.current,
      [start, end] = offsets(n);
    $("current").textContent = pad(n);
    $("chunks").textContent = " / " + pad(r().chunks);
    $("fragment").textContent = fragment(n) || "∅";
    $("offset").textContent = start + "–" + end + " B";
    $("back").disabled = n === 1;
    $("next").disabled = n === r().chunks;
    $("play").disabled = r().chunks === 1;
    refreshChart();
    renderDetail();
    $("diagnosis").innerHTML = diagnosis();
  }
  function stop() {
    clearTimeout(data.timer);
    data.timer = 0;
    $("play").innerHTML = ico("play");
    $("play").setAttribute("aria-label", "播放");
  }
  function jump(n) {
    stop();
    data.focusRange = null;
    data.current = Math.max(1, Math.min(r().chunks, n));
    showFrame();
  }
  function tick() {
    if (data.current >= r().chunks) {
      stop();
      return;
    }
    const speed = Number($("speed").value);
    const total = r().chunks;
    const stride = Math.max(1, Math.ceil(total / 480));
    data.timer = setTimeout(
      () => {
        let next = Math.min(total, data.current + stride);
        for (let i = data.current + 1; i < next; i++)
          if (data.eventMap.has(i) || data.issueMap.has(i)) {
            next = i;
            break;
          }
        data.current = next;
        showFrame();
        tick();
      },
      Math.max(30, Math.min(650, (11000 / total) * stride)) / speed,
    );
  }
  function play() {
    data.focusRange = null;
    if (data.timer) {
      stop();
      return;
    }
    if (r().chunks === 1) {
      chunkDialog();
      return;
    }
    if (data.current === r().chunks) {
      data.current = 1;
      showFrame();
    }
    $("play").innerHTML = ico("pause");
    $("play").setAttribute("aria-label", "暂停");
    tick();
  }

  function modal(title, html, footer = "") {
    stop();
    $("dialogTitle").textContent = title;
    $("dialogBody").innerHTML = html;
    $("dialogFoot").innerHTML = footer;
    $("dialogError").hidden = true;
    if (!$("dialog").open) $("dialog").showModal();
    $("dialogBody").scrollTop = 0;
    on("cancel", () => $("dialog").close());
  }
  function errorMessage(error) {
    const message = error?.message || String(error);
    if (!$("dialog").open) {
      toast(message);
      return;
    }
    $("dialogError").textContent = message;
    $("dialogError").hidden = false;
  }
  async function task(fn) {
    const body = $("dialogBody");
    if (body.inert) return;
    body.inert = $("dialogFoot").inert = true;
    $("dialogError").hidden = true;
    try {
      await fn();
    } catch (e) {
      errorMessage(e);
    } finally {
      body.inert = $("dialogFoot").inert = false;
    }
  }
  // Retain numeric lexemes such as 1.0 and integers beyond 2^53 during
  // browser round-trips. The comparison engine itself always runs in Python.
  function parsePayload(text) {
    return JSON.parse(text, (_key, value, context) => {
      if (
        typeof value === "number" &&
        context?.source &&
        typeof JSON.rawJSON === "function" &&
        context.source !== String(value)
      )
        return JSON.rawJSON(context.source);
      return value;
    });
  }
  async function post(path, item, extra = {}) {
    if (archive) throw new Error("当前为离线报告，启动本地服务后可重新解析。");
    const res = await fetch("/api/" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ case: item, ...extra }),
    });
    if (!res.ok) throw new Error((await res.json()).error || "回放失败");
    return path === "html" ? res.blob() : parsePayload(await res.text());
  }
  function install(entry, replaceCurrent = false) {
    const old = replaceCurrent && data.selected?.local ? data.entries.indexOf(data.selected) : -1;
    entry.local = true;
    entry.id = "local-" + ++data.imported;
    if (old >= 0) data.entries.splice(old, 1);
    data.entries.unshift(entry);
    data.filter = "all";
    data.collapsed.delete("local");
    $("search").value = "";
    $("dialog").close();
    choose(entry);
    $("cases").scrollTop = 0;
  }
  function nativeCase() {
    const result = { ...c(), parser: "native", format: r().format };
    if (result.recording && !result.expected) result.expected = result.recording.batch;
    delete result.recording;
    result.reproduction = {
      ignore_ids: c().reproduction?.ignore_ids === true,
      require_baseline: c().reproduction?.require_baseline === true,
    };
    delete result.cuts;
    result.strategy = r().strategy === "cuts" ? "chars:8" : r().strategy;
    if (c().recording || c().parser !== "native") {
      result.notes = "使用原始输入和基准在内置解析器上重新分块。";
      result.source = { category: "fixture" };
    }
    return result;
  }
  function chunkDialog() {
    const n = data.current,
      [start, end] = offsets(n);
    const bytes = data.bytes.subarray(start, end);
    const events = data.eventMap.get(n) || [];
    modal(
      "分块 #" + pad(n) + " / " + r().chunks,
      '<div class="preview"><p>字节区间 [' +
        start +
        ", " +
        end +
        ") · " +
        bytes.length +
        " B · UTF-8</p><br>" +
        codeBlock("原始内容", new TextDecoder().decode(bytes)) +
        codeBlock("十六进制", hex(bytes.subarray(0, 1024)) + (bytes.length > 1024 ? " …" : "")) +
        codeBlock("解析事件", events.map((e) => e.kind + "  " + e.detail).join("\n") || "本块没有调用输出") +
        "</div>",
      button("prevChunk", "上一块", "back") +
        button("nextChunk", "下一块", "next") +
        button("cancel", "完成", "", "btn primary"),
    );
    $("prevChunk").disabled = n === 1;
    $("nextChunk").disabled = n === r().chunks;
    on("prevChunk", () => {
      jump(n - 1);
      chunkDialog();
    });
    on("nextChunk", () => {
      jump(n + 1);
      chunkDialog();
    });
  }
  const option = (value, label, selected) =>
    '<option value="' +
    esc(value) +
    '"' +
    (selected === value ? " selected" : "") +
    ">" +
    esc(label) +
    "</option>";
  function checkOptions(flags = {}) {
    return (
      '<div class="wide check-options"><label><input type="checkbox" id="ignoreIds" ' +
      (flags.ignore_ids ? "checked" : "") +
      ">忽略跨请求 ID 差异</label>" +
      '<label><input type="checkbox" id="requireBaseline" ' +
      (flags.require_baseline ? "checked" : "") +
      ">要求比较基准</label></div>"
    );
  }
  function readOptions() {
    return { ignore_ids: $("ignoreIds").checked, require_baseline: $("requireBaseline").checked };
  }
  function configure() {
    const recorded = !!c().recording;
    const [mode, num, seed] = r().strategy.split(":");
    const canShrink = !recorded && !r().ok && r().chunks > 1;
    const parser = c().parser;
    const modes = {
      full: "完整输入",
      chars: "固定字符数",
      bytes: "固定字节数",
      random: "随机字节数",
      cuts: "指定字节切点",
    };
    const inputs =
      '<div class="form-grid">' +
      (recorded
        ? '<div class="notice wide">当前记录绑定 ' +
          esc(r().engine) +
          " " +
          esc(r().version) +
          " 的实测切点。应用后，内置解析器将重新处理相同输入，并与实测的非流式结果比对。原记录仍保留在案例库。</div>"
        : "") +
      '<label class="wide">解析器<select class="field" id="parser">' +
      option("native", "StreamCheck · 内置参考解析器", parser) +
      (!isWire()
        ? option("single", "故障模拟 · 每块仅输出首个调用", parser)
        : r().protocol === "ollama"
          ? option("merge", "故障模拟 · 合并所有调用", parser)
          : "") +
      "</select></label>" +
      '<label>分块方式<select class="field" id="strategy">' +
      Object.entries(modes)
        .map(([v, l]) => option(v, l, mode))
        .join("") +
      "</select></label>" +
      '<label id="widthLabel"><span id="widthName">每块字符数</span><input class="field" id="width" type="number" min="1" max="2147483647" value="' +
      esc(num || 8) +
      '"></label>' +
      '<label id="seedLabel">随机种子<input class="field" id="seed" type="number" min="0" max="2147483647" value="' +
      esc(seed || 42) +
      '"></label>' +
      '<label class="wide" id="cutsLabel">切点列表 · 从 0 开始的字节偏移<textarea class="field" rows="3" id="cuts" placeholder="例如 6, 18, 42">' +
      esc((c().cuts || []).join(", ")) +
      "</textarea></label>" +
      checkOptions(c().reproduction) +
      '<p class="wide hint">输入共 ' +
      r().bytes +
      " 字节。字符分块按 Unicode 码点计数，字节分块可以切入单个汉字。两者都不等同于模型 token。</p></div>";
    modal(
      "回放设置",
      inputs,
      (canShrink ? button("shrink", "缩减切点", "sliders", "btn first") : "") +
        button("edit", "编辑输入", "edit") +
        button("apply", "应用并回放", "play", "btn primary"),
    );
    function sync() {
      const v = $("strategy").value;
      $("widthLabel").hidden = ["full", "cuts"].includes(v);
      $("widthName").textContent = { random: "最大字节数", chars: "每块字符数", bytes: "每块字节数" }[v] || "";
      $("seedLabel").hidden = v !== "random";
      $("cutsLabel").hidden = v !== "cuts";
    }
    sync();
    $("strategy").onchange = sync;
    on("edit", () => importDialog(true));
    on("apply", () =>
      task(async () => {
        const item = nativeCase();
        item.parser = $("parser").value;
        item.reproduction = readOptions();
        const v = $("strategy").value;
        if (v === "cuts") {
          item.cuts = $("cuts")
            .value.trim()
            .split(/[,，\s]+/)
            .map(Number);
          item.strategy = "full";
        } else
          item.strategy =
            v === "full" ? v : v + ":" + $("width").value + (v === "random" ? ":" + $("seed").value : "");
        if (item.parser !== "native") item.notes = "在本机模拟故障，查看分块对调用解析的影响。";
        install(await post("analyze", item), true);
        toast("已重新解析 " + r().chunks + " 个分块");
      }),
    );
    on("shrink", () =>
      task(async () => {
        const before = r().chunks;
        const result = await post("minimize", c());
        install(result.entry, true);
        toast("保留相同诊断，" + before + " → " + r().chunks + " 块 · 尝试 " + result.trials + " 次");
      }),
    );
  }
  function hasExperiment() {
    const sample = data.experiment?.[0]?.entry.report;
    return (
      sample &&
      c().recording &&
      r().sha256 === sample.sha256 &&
      r().engine === sample.engine &&
      r().version === sample.version
    );
  }
  function experimentDialog() {
    modal(
      "xLAM 分块实测",
      "<p>同一份 57 字节输入，由 vLLM v0.34.0 的解析器逐次独立运行。选择数字查看对应的实测增量。</p>" +
        '<div class="experiment-switch"><button id="widths">固定字符宽度</button><button id="splits">单个字节切点</button></div>' +
        '<div id="experimentStats"></div><div id="experimentGrid"></div>' +
        '<div class="experiment-key"><span><i></i>通过</span><span><i></i>无效 JSON</span><span><i></i>未输出参数</span></div><p id="experimentHint"></p>',
      (archive ? "" : button("referenceMatrix", "内置解析器对照", "grid", "btn first")) +
        button("cancel", "关闭"),
    );
    function show(mode) {
      const fixed = mode === "widths";
      for (const field of ["widths", "splits"]) $(field).classList.toggle("active", mode === field);
      const runs = data.experiment.filter((row) => row.spec.startsWith("chars:") === fixed);
      const passed = runs.filter((row) => row.entry.report.ok).length;
      $("experimentStats").textContent =
        runs.length + " 种分块  ·  " + passed + " 通过  ·  " + (runs.length - passed) + " 异常";
      $("experimentHint").textContent = fixed
        ? "数字为每块的字符数。字符宽度与模型 token 数不同。"
        : "数字为第一块结束时的字节偏移。0 是不切分的整块对照。";
      $("experimentGrid").innerHTML = runs
        .map(({ spec, entry }, i) => {
          const width = Number(spec.split(":")[1] || 0);
          const state = entry.report.ok
            ? "ok"
            : entry.report.findings[0].code === "INVALID_ARGUMENTS"
              ? "invalid"
              : "empty-args";
          const here =
            entry.report.strategy === r().strategy &&
            JSON.stringify(r().ends) === JSON.stringify(entry.report.ends);
          const title =
            (fixed ? "字符宽度 " : "切点 ") +
            width +
            " · " +
            (entry.report.ok ? "通过" : entry.report.findings[0].code);
          return (
            '<button data-experiment="' +
            i +
            '" class="cell ' +
            state +
            " " +
            (here ? "here" : "") +
            '" title="' +
            esc(title) +
            '" aria-label="' +
            esc(title) +
            '">' +
            width +
            "</button>"
          );
        })
        .join("");
      $("experimentGrid").onclick = (e) => {
        const btn = e.target.closest("[data-experiment]");
        if (!btn) return;
        const pick = runs[Number(btn.dataset.experiment)].entry;
        if (!data.entries.some((item) => item.id === pick.id)) {
          if (data.entries[0]?.trial) data.entries.shift();
          data.entries.unshift({ ...pick, trial: true });
        }
        $("dialog").close();
        data.filter = "all";
        data.collapsed.delete("recorded");
        $("search").value = "";
        choose(data.entries.find((item) => item.id === pick.id));
        $("cases").scrollTop = 0;
      };
    }
    on("widths", () => show("widths"));
    on("splits", () => show("splits"));
    on("referenceMatrix", matrixDialog);
    show(r().strategy === "cuts" || r().strategy === "full" ? "splits" : "widths");
  }
  function matrixDialog() {
    const recorded = !!c().recording;
    const item = recorded ? nativeCase() : { ...c() };
    delete item.cuts;
    modal(
      "分块测试",
      '<div class="notice">' +
        (recorded
          ? "固定的实测记录不能改变切点。以下测试使用内置参考解析器，保留原始输入和非流式基准。"
          : "对同一份输入运行六种分块策略。选择一行查看对应回放。") +
        '</div><div id="matrixList" class="matrix">正在检查…</div>',
      button("cancel", "关闭"),
    );
    task(async () => {
      const rows = (await post("matrix", item)).runs;
      if (!$("matrixList")) return;
      $("matrixList").innerHTML = rows
        .map(
          (result, i) =>
            '<button data-plan="' +
            i +
            '"><span>' +
            esc(specLabel(result.strategy)) +
            '</span><span class="mono">' +
            result.chunks +
            " 块</span><span>" +
            result.actual.length +
            ' 调用</span><span class="status ' +
            (result.ok ? "" : "failed") +
            '">' +
            ico(result.ok ? "check" : "fail") +
            (result.ok ? "通过" : "异常") +
            "</span></button>",
        )
        .join("");
      $("matrixList").onclick = (e) => {
        const btn = e.target.closest("[data-plan]");
        if (btn)
          task(async () =>
            install(
              await post("analyze", { ...item, strategy: rows[Number(btn.dataset.plan)].strategy }),
              true,
            ),
          );
      };
    });
  }
  function importDialog(edit = false) {
    const initial = edit ? nativeCase() : null;
    const fields =
      '<div class="form-grid">' +
      '<button class="drop wide" id="drop">' +
      ico("upload") +
      '选择或拖入文件 <span class="hint">.case.json · .sse · .ndjson · .txt · .json</span></button>' +
      '<input type="file" id="file" hidden>' +
      '<label>案例名称<input class="field" maxlength="200" id="caseName" placeholder="本地案例" value="' +
      esc(initial?.name || "") +
      '"></label>' +
      '<label>输入格式<select class="field" id="format">' +
      Object.entries({
        auto: "自动识别",
        sse: "SSE",
        ndjson: "NDJSON",
        json: "工具调用 JSON",
        mistral: "Mistral 数组",
        hermes: "Hermes 标签",
      })
        .map(([v, l]) => option(v, l, initial?.format || "auto"))
        .join("") +
      "</select></label>" +
      '<label class="wide">原始模型输出或流式响应<textarea spellcheck="false" class="field" rows="6" id="raw" placeholder="粘贴原始输出、SSE 事件或完整的 .case.json 文件"></textarea></label>' +
      '<label class="wide">非流式基准（可选）<textarea class="field" spellcheck="false" rows="3" id="expect" placeholder="粘贴非流式响应或预期的工具调用数组"></textarea></label>' +
      checkOptions(initial?.reproduction) +
      '<p class="wide hint">数据只在本机处理。单个输入上限 512 KiB，刷新后会清空本次导入。仅有流式记录时，建议提供独立基准以检查上游漏发。</p></div>';
    modal(
      edit ? "编辑输入" : "导入数据",
      fields,
      button("sample", "填入示例", "braces", "text-link first") +
        button("cancel", "取消") +
        button("run", "检查输入", "play", "btn primary"),
    );
    let optionsChanged = false;
    $("ignoreIds").onchange = $("requireBaseline").onchange = () => {
      optionsChanged = true;
    };
    let original = initial?.input,
      originalB64 = initial?.input_b64;
    $("raw").value = original ?? (originalB64 ? "[二进制输入 · 保留原始字节]" : "");
    $("expect").value = initial?.expected ? pretty(initial.expected) : "";
    $("raw").oninput = () => {
      original = undefined;
      originalB64 = null;
    };
    async function loadFile(file) {
      if (!file) return;
      if (file.size > 16 * 1024 * 1024) throw new Error("文件大小超过 16 MiB");
      const body = new Uint8Array(await file.arrayBuffer());
      originalB64 = null;
      try {
        original = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(body);
        $("raw").value = original;
        if (!optionsChanged && file.name.endsWith(".case.json")) {
          try {
            const saved = JSON.parse(original.trim()).reproduction || {};
            $("ignoreIds").checked = saved.ignore_ids === true;
            $("requireBaseline").checked = saved.require_baseline === true;
          } catch {
            /* raw input is validated by the server */
          }
        }
      } catch {
        if (body.length > 512 * 1024) throw new Error("二进制输入上限为 512 KiB");
        let str = "";
        for (let i = 0; i < body.length; i += 8192) str += String.fromCharCode(...body.subarray(i, i + 8192));
        originalB64 = btoa(str);
        original = undefined;
        $("raw").value = "[二进制输入 · 保留原始字节]";
      }
      $("caseName").value = file.name.slice(0, 200);
      $("format").value = "auto";
      $("expect").value = "";
    }
    on("drop", () => $("file").click());
    $("file").onchange = () => task(() => loadFile($("file").files[0]));
    $("drop").ondragover = (e) => {
      e.preventDefault();
      $("drop").classList.add("drag");
    };
    $("drop").ondragleave = () => $("drop").classList.remove("drag");
    $("drop").ondrop = (e) => {
      e.preventDefault();
      $("drop").classList.remove("drag");
      task(() => loadFile(e.dataTransfer.files[0]));
    };
    on("sample", () => {
      $("raw").value =
        '[TOOL_CALLS] [{"name":"get_weather","arguments":{"city":"北京"}},{"name":"get_weather","arguments":{"city":"上海"}}]';
      $("raw").oninput();
      $("caseName").value = "自定义天气查询";
      $("format").value = "auto";
      $("expect").value = "";
    });
    on("run", () =>
      task(async () => {
        const raw = original ?? $("raw").value;
        if (!originalB64 && !raw.trim()) throw new Error("请粘贴输入或选择文件。");
        const name = $("caseName").value.trim() || "本地案例 " + (data.imported + 1);
        const format = $("format").value;
        let item = {
          schema: "streamcheck/1",
          name,
          format,
          strategy: "chars:8",
          ...(originalB64 ? { input_b64: originalB64 } : { input: raw }),
        };
        let imported = null;
        if (!originalB64 && raw.trim().startsWith("{")) {
          try {
            imported = JSON.parse(raw.trim());
          } catch {
            /* leave malformed JSON to the inspector */
          }
        }
        if (imported?.schema === "streamcheck/1") {
          item = null;
        } else if (name.endsWith(".case.json")) {
          throw new Error("复现文件无效，需包含 streamcheck/1 格式的 JSON。");
        }
        const expectedText = $("expect").value.trim();
        const next = await post("analyze", item, {
          ...(item === null ? { caseText: raw } : {}),
          ...(item !== null || optionsChanged ? { options: readOptions() } : {}),
          ...(expectedText ? { expectedText } : {}),
        });
        install(next, edit);
        toast("回放完成 · " + r().chunks + " 个分块");
      }),
    );
  }

  function help() {
    modal(
      "使用指南",
      "<h3>从一次异常开始</h3><p>在案例库选择记录。时间线中，每根柱的高度代表相对字节数，绿色代表调用输出，红色表示可定位的异常。长输入会自动把相邻分块归组。点击、拖动或用方向键定位到单个分块。</p>" +
        "<h3>如何判断调用丢失</h3><p>对比表以选择分支和工具索引配对。点击一行查看函数名、调用 ID 和参数。缺失通常要到流结束才能确认，定位位置表示可观察到问题的时刻。</p>" +
        "<h3>三类证据</h3><p>实测记录使用固定版本的解析器代码，在隔离环境中生成，未启动模型服务。协议样例用于验证消息格式。故障模拟用于观察错误实现对分块的敏感度。</p>" +
        (archive
          ? "<h3>当前为单文件报告</h3><p>回放、事件和导出案例均可离线使用。若要修改输入或重新分块，请在项目目录运行 <code>python3 -m streamcheck ui --open</code>。</p>"
          : "<h3>检查自己的数据</h3><p>用“导入数据”载入模型原文或一条完整的响应流。重新分块仅模拟传输边界，无法恢复上游已经遗漏的调用。建议同时提供独立的非流式结果。</p>") +
        "<h3>快捷键</h3><p><kbd>空格</kbd> 播放或暂停　<kbd>←</kbd> <kbd>→</kbd> 逐块移动　<kbd>⌘ K</kbd> 搜索　<kbd>Esc</kbd> 关闭</p>" +
        "<h3>导出前检查内容</h3><p>案例和报告包含实际输入、输出和参数。向他人分享前请移除访问凭据和个人数据。</p>",
      button("cancel", "知道了", "", "btn primary"),
    );
  }
  function peersDialog(entries) {
    const sameCuts = entries.every((e) => JSON.stringify(e.report.ends) === JSON.stringify(r().ends));
    const info = sameCuts
      ? "输入、切点和比较基准相同，可直接查看不同版本的调用结果。"
      : "输入和比较基准相同，分块边界不同。切点变化也会影响解析结果。";
    const list = entries
      .map((item, i) => {
        const row = item.report;
        const title = esc(row.engine) + " " + esc(row.version);
        const code = row.findings.map((f) => f.code).join(" · ");
        return (
          '<button class="peer" data-peer="' +
          i +
          '"><span><strong>' +
          title +
          "</strong><small>" +
          esc(specLabel(row.strategy)) +
          " · " +
          row.chunks +
          " 块 · " +
          row.actual.length +
          " / " +
          row.expected.length +
          " 调用</small>" +
          (code ? "<code>" + esc(code) + "</code>" : "") +
          '</span><span class="status ' +
          (row.ok ? "" : "failed") +
          '">' +
          ico(row.ok ? "check" : "fail") +
          (row.ok ? "通过" : "异常") +
          "</span>" +
          ico("right") +
          "</button>"
        );
      })
      .join("");
    modal(
      "同一输入的回放对照",
      '<div class="notice">' + info + '</div><div class="peers">' + list + "</div>",
      button("cancel", "关闭"),
    );
    document.querySelectorAll("[data-peer]").forEach(
      (el) =>
        (el.onclick = () => {
          $("dialog").close();
          data.filter = "all";
          $("search").value = "";
          const selected = entries[Number(el.dataset.peer)];
          data.collapsed.delete(category(selected));
          choose(selected);
          $("cases").querySelector(".active")?.scrollIntoView({ block: "nearest" });
        }),
    );
  }
  function notes() {
    const report = r();
    modal(
      "案例说明",
      "<h3>" +
        esc(report.name) +
        "</h3><p>" +
        esc(c().notes || "本次会话导入的数据。") +
        "</p><h3>运行信息</h3><p>" +
        esc(report.engine) +
        " " +
        esc(report.version) +
        " · " +
        esc(report.protocol || report.format) +
        " · " +
        esc(specLabel(report.strategy)) +
        "</p><h3>比较依据</h3><p>" +
        esc(oracle[report.oracle]) +
        '</p><h3>输入 SHA-256</h3><p class="mono">' +
        esc(report.sha256) +
        "</p>" +
        (c().recording
          ? "<h3>验证范围</h3><p>回放已记录的函数名和参数增量。该记录只对应指定输入、解析器版本与切点。它不代表端到端推理服务的表现。</p>"
          : ""),
      button("cancel", "关闭"),
    );
  }
  function download(blob, suffix) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const safeName = r()
      .name.replace(/[^\p{L}\p{N}._-]+/gu, "_")
      .slice(0, 70);
    a.href = url;
    a.download = (safeName || "streamcheck") + suffix;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 5000);
  }
  function exportJson(value, suffix) {
    download(new Blob([pretty(value) + "\n"], { type: "application/json" }), suffix);
  }
  function exportMenu(show) {
    $("exportMenu").hidden = !show;
    $("export").setAttribute("aria-expanded", String(show));
  }
  function hoverChart(e) {
    const chart = $("chart"),
      rect = chart.getBoundingClientRect();
    const x = Math.max(0, Math.min(rect.width - 0.01, e.clientX - rect.left));
    const n = 1 + Math.floor((x / rect.width) * r().chunks);
    const tip = $("tip");
    const [a, b] = offsets(n);
    tip.textContent = "#" + pad(n) + " · " + (b - a) + " B  " + fragment(n);
    tip.hidden = false;
    tip.style.left = Math.min(rect.width - tip.offsetWidth, Math.max(0, x - tip.offsetWidth / 2)) + "px";
    if (e.buttons === 1 && e.pointerType === "mouse" && n !== data.current) jump(n);
    return n;
  }
  function search() {
    if (innerWidth <= 960) document.body.classList.add("open-side");
    $("search").focus();
    $("search").select();
  }
  function bind() {
    on("menu", () => document.body.classList.add("open-side"));
    for (const id of ["closeSide", "shade"]) on(id, () => document.body.classList.remove("open-side"));
    $("search").oninput = renderSide;
    on("filters", (e) => {
      const btn = e.target.closest("[data-filter]");
      if (btn) {
        data.filter = btn.dataset.filter;
        renderSide();
      }
    });
    on("cases", (e) => {
      const item = e.target.closest("[data-entry]"),
        group = e.target.closest("[data-group]");
      if (item) choose(data.entries.find((x) => x.id === item.dataset.entry));
      if (group) {
        const key = group.dataset.group;
        if (data.collapsed.has(key)) data.collapsed.delete(key);
        else data.collapsed.add(key);
        renderSide();
      }
    });
    on("play", play);
    on("back", () => jump(data.current - 1));
    on("next", () => jump(data.current + 1));
    on("chunkInfo", chunkDialog);
    on("help", help);
    on("notes", notes);
    on("configure", configure);
    on("import", () => importDialog(false));
    on("chart", (e) => {
      jump(hoverChart(e));
      $("tip").hidden = true;
    });
    $("chart").onpointermove = hoverChart;
    $("chart").onpointerleave = () => ($("tip").hidden = true);
    on("tabs", (e) => {
      const tab = e.target.closest("[data-tab]");
      if (tab) {
        data.focusRange = null;
        data.tab = tab.dataset.tab;
        renderDetail();
      }
    });
    on("detail", (e) => {
      const row = e.target.closest("[data-row]");
      if (row) {
        stop();
        const k = row.dataset.row;
        if (data.expanded.has(k)) data.expanded.delete(k);
        else data.expanded.add(k);
        renderDetail();
      }
    });
    on("workspace", (e) => {
      const source = e.target.closest("[data-origin]");
      if (source) {
        stop();
        data.tab = "source";
        data.focusRange = source.dataset.origin.split(",").map(Number);
        renderDetail();
        $("inspection").scrollIntoView({ block: "nearest" });
        return;
      }
      const btn = e.target.closest("[data-jump]");
      if (btn) {
        if (btn.dataset.diagnostic) data.tab = "source";
        jump(Number(btn.dataset.jump));
        if (btn.dataset.diagnostic) $("inspection").scrollIntoView({ block: "nearest" });
      }
    });
    on("closeDialog", () => $("dialog").close());
    on("export", () => exportMenu($("exportMenu").hidden));
    document.addEventListener("click", (e) => {
      if (!e.target.closest("#export")) exportMenu(false);
    });
    on("exportCase", () => exportJson(c(), ".case.json"));
    on("exportJson", () => exportJson(r(), ".report.json"));
    on("exportHtml", () => task(async () => download(await post("html", c()), ".html")));
    document.addEventListener("keydown", (e) => {
      if ($("dialog").open) return;
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        search();
        return;
      }
      if (e.key === "Escape") {
        exportMenu(false);
        document.body.classList.remove("open-side");
        return;
      }
      if (e.metaKey || e.altKey || e.ctrlKey || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
      if (e.target.dataset.tab && ["ArrowRight", "ArrowLeft"].includes(e.key)) {
        e.preventDefault();
        const tabs = ["compare", "events", "source"];
        data.tab = tabs[(tabs.indexOf(data.tab) + (e.key === "ArrowRight" ? 1 : 2)) % 3];
        renderDetail();
        $("tab-" + data.tab).focus();
        return;
      }
      if (e.code === "Space" && !e.target.closest("button,a")) {
        e.preventDefault();
        play();
      } else if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
        e.preventDefault();
        jump(data.current + (e.key === "ArrowLeft" ? -1 : 1));
      } else if (e.target === $("chart") && ["Home", "End"].includes(e.key)) {
        e.preventDefault();
        jump(e.key === "Home" ? 1 : r().chunks);
      }
    });
    new ResizeObserver(() => drawChart()).observe($("chart"));
  }
  async function init() {
    const dataset = parsePayload(archive ? archive.textContent : await (await fetch("/api/corpus")).text());
    if (!dataset.entries.length) throw new Error("没有可用的回放记录。");
    data.experiment = dataset.experiment;
    data.entries = dataset.entries;
    $("version").textContent = "v" + dataset.version;
    if (archive) {
      $("mode").textContent = "离线报告";
      for (const id of ["import", "configure", "exportHtml"]) $(id).hidden = true;
    }
    bind();
    choose(data.entries[0]);
  }
  init().catch((e) => {
    $("loading").hidden = false;
    $("loading").textContent = "加载失败 · " + e.message;
    console.error(e);
  });
})();
