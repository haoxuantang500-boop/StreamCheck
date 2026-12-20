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
    json: "Tool call JSON",
    mistral: "Mistral",
    hermes: "Hermes",
  };
  const categories = {
    local: "Imported",
    recorded: "Recorded runs",
    fixture: "Protocol fixtures",
    simulation: "Fault simulations",
  };
  const oracle = {
    explicit: "External baseline",
    batch: "Full-input parse",
    "adapter-batch": "Non-streaming parser output",
    "wire-replay": "Whole-stream replay",
    "final-output": "Completion snapshot",
    none: "No valid baseline",
  };
  const stages = {
    model: "Model output",
    decode: "Text decoding",
    framing: "Event framing",
    assembly: "Delta assembly",
    protocol: "Protocol",
    arguments: "Argument parsing",
    comparison: "Call comparison",
  };
  const reasons = {
    MISSING_CALL: "Missing call",
    EXTRA_CALL: "Extra call",
    INVALID_ARGUMENTS: "Invalid arguments",
    MISSING_ARGUMENTS: "Missing arguments",
    MERGED_CALL: "Merged calls",
    POSSIBLE_MERGE: "Possible merge",
    INDEX_GAP: "Index gap",
    ARGUMENT_TYPE: "Type mismatch",
    SNAPSHOT_MISMATCH: "Snapshot mismatch",
    ARGUMENT_VALUE: "Value mismatch",
    INVALID_UTF8: "Invalid encoding",
    INVALID_FRAME: "Invalid frame",
    MISSING_TERMINATOR: "Truncated stream",
    MISSING_INDEX: "Missing index",
    MISSING_NAME: "Missing name",
    ID_CONFLICT: "ID conflict",
    INCOMPLETE_FRAME: "Incomplete frame",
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
  const countLabel = (n, unit) => n + " " + unit + (Number(n) === 1 ? "" : "s");
  const searchKey = /Mac|iPhone|iPad/.test(navigator.platform) ? "⌘ K" : "Ctrl K";
  $("searchKey").textContent = searchKey;
  const specLabel = (spec) => {
    const [mode, n, seed] = spec.split(":");
    return (
      {
        full: "Single chunk",
        char: "1 char per chunk",
        chars: countLabel(n, "char") + " per chunk",
        bytes: countLabel(n, "byte") + " per chunk",
        random: "1–" + n + " B · seed " + seed,
        cuts: "Custom byte offsets",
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
      ["all", "All", matches.length],
      ["failed", "Failed", failed],
      ["pass", "Passed", matches.length - failed],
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
              (e.report.ok ? "Passed" : "Failed") +
              '" class="status-dot ' +
              (e.report.ok ? "" : "failed") +
              '"></span></button>'
            );
          })
          .join("");
      }
      grouped += "</section>";
    }
    $("cases").innerHTML = grouped || '<div class="empty">No matching cases</div>';
  }
  function updateTitle() {
    const report = r(),
      entry = data.selected;
    document.title = report.name + " · StreamCheck";
    $("name").textContent = report.name;
    const first = report.findings[0];
    $("badge").className = "badge" + (report.ok ? "" : " failed");
    $("badge").innerHTML =
      ico(report.ok ? "check" : "alert") + (report.ok ? "Passed" : reasons[first.code] || "Issue found");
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
      if (category(entry) === "simulation" || c().parser !== "native") parts.push("Simulation");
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
    if (peers.length) parts.push(button("peers", "Compare runs", "columns", "text-link teal"));
    $("meta").innerHTML = parts.join(sep);
    on("peers", () => peersDialog([entry, ...peers]));
    $("spec").innerHTML =
      (c().recording ? ico("lock") : "") + esc(specLabel(report.strategy)) + " · " + report.bytes + " B";
    $("spec").title = c().recording
      ? "This recording has fixed boundaries. Use Replay settings to switch to the reference parser."
      : report.strategy;
    $("origin").textContent =
      (c().recording ? "Recording" : c().parser !== "native" ? "Simulation" : "Reference parser") +
      "  ·  " +
      (oracle[report.oracle] || report.oracle) +
      "  ·  UTF-8" +
      (c().reproduction?.ignore_ids ? "  ·  Ignoring cross-request IDs" : "") +
      (c().reproduction?.require_baseline ? "  ·  Baseline required" : "");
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
        else if (e.arguments && e.arguments.length > 1) markers.push({ g, text: "Argument delta" });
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
        width,
        196,
        20 + Array.from(text.slice(0, 26)).reduce((sum, ch) => sum + (ch.charCodeAt(0) > 127 ? 12 : 7), 0),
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
      tag(group(first.chunk), "#" + first.chunk + " " + (reasons[first.code] || "Failed"), true);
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
    $("chart").setAttribute("aria-valuetext", "Chunk " + n + " of " + r().chunks);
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
      {
        "wire-replay": "Whole-stream replay",
        "final-output": "Final snapshot",
        none: "No baseline",
        explicit: "External baseline",
      }[report.oracle] || "Non-streaming";
    if (!keys.size)
      return (
        '<div class="empty">' +
        (atEnd ? "No tool calls in this replay" : "Waiting for tool calls…") +
        "</div>"
      );
    let html =
      '<div class="compare-grid compare-head"><span>Tool call</span><span>' +
      oracleLabel +
      ' <b class="number">' +
      (report.expected ? exp.size : "–") +
      '</b></span><span>Stream <b class="number">' +
      got.size +
      "</b></span><span>Status</span><span></span></div>";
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
          ? "Receiving"
          : "Pending"
        : lost
          ? "Missing"
          : !before && report.expected
            ? "Extra"
            : changed
              ? after?.arguments === null
                ? "Invalid"
                : "Changed"
              : report.expected
                ? "Match"
                : "Received";
      const open = data.expanded.has(k);
      const received = !after
        ? '<span class="' +
          (lost ? "unreceived" : "waiting") +
          '">' +
          (lost ? "No call received" : "Waiting for data") +
          "</span>"
        : !done
          ? '<span class="waiting">Assembling…</span>'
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
        esc(call.name || "Unnamed") +
        "</strong></span>" +
        '<span class="arg" data-label="' +
        oracleLabel +
        '"><code>' +
        (before ? jsonColor(before.arguments) : "—") +
        "</code></span>" +
        '<span class="arg" data-label="Stream">' +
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
            (after.arguments === null ? "\n\nRaw arguments\n" + after.raw : "")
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
              ? "Stream · #" +
                  after.first_chunk +
                  "–#" +
                  after.last_chunk +
                  " · " +
                  countLabel(after.deltas, "update")
              : "Stream",
            raw,
          ) +
          "</div>";
      }
    }
    return html;
  }
  function eventView() {
    const events = r().events;
    if (!events.length) return '<div class="empty">No tool call deltas or completion events</div>';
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
        ? '<p class="notice">Showing the first ' +
          events.length +
          " events. Diagnostics use the entire input.</p>"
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
        ? button("copy", "Copy", "copy", "text-link")
        : view === "events"
          ? button("follow", "Current chunk", "target", "text-link")
          : hasExperiment()
            ? button("experiment", "Chunk experiment", "grid", "text-link teal")
            : !archive
              ? button("matrix", "Test chunking", "grid", "text-link teal")
              : "";
    $("detail").innerHTML =
      view === "source" ? sourceView() : view === "events" ? eventView() : compareView();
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
        toast(c().input_b64 ? "Copied Base64 data" : "Copied raw input");
      } catch {
        toast("Clipboard access blocked. Select the text to copy it.");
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
      let text = final ? "Stream matches the baseline" : "Receiving model output",
        copy = final
          ? "Call counts, function names and JSON arguments match."
          : "Replayed " + data.current + " of " + report.chunks + " chunks. Waiting for more output.";
      const wireOnly = report.oracle === "wire-replay";
      if (final && wireOnly) {
        text = "Replaying the same stream produced identical calls";
        copy =
          "This checks chunk boundaries only. Supply an independent baseline to find calls omitted upstream.";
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
            title = "Missing tool call #" + f.index + (arg ? " · " + arg : "");
            if (f.source_chunk && f.evidence === "eof")
              copy =
                "The input object closed in chunk " +
                f.source_chunk +
                ". The stream ended at chunk " +
                f.chunk +
                " without a matching call.";
            else if (f.evidence === "discard")
              copy = "The simulated parser skipped this call in chunk " + f.chunk + ".";
            else
              copy =
                "The baseline includes " +
                ref.name +
                " " +
                JSON.stringify(ref.arguments) +
                ". The stream has no matching call.";
          } else if (f.code === "INVALID_ARGUMENTS") {
            title = "Tool arguments contain invalid JSON";
            copy =
              "Last update at chunk " + f.chunk + ". Received " + JSON.stringify(f.actual) + ". " + f.message;
          } else if (f.expected !== undefined || f.actual !== undefined) {
            copy = "Expected " + (f.expected ?? "—") + ", received " + (f.actual ?? "—") + ".";
          } else {
            copy =
              (stages[f.stage] || f.stage) +
              " · chunk " +
              f.chunk +
              " · " +
              countLabel(f.end, "byte") +
              " read.";
          }
          const origin =
            Number.isInteger(f.source_start) && f.source_end > f.source_start
              ? '<button class="original-call" data-origin="' +
                f.source_start +
                "," +
                f.source_end +
                '">Show in source' +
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
            "Jump to #" +
            f.chunk +
            "</button></div>"
          );
        })
        .join("") +
      (report.issues > report.findings.length
        ? '<p class="hint">Showing the first ' + report.findings.length + " findings.</p>"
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
    $("play").setAttribute("aria-label", "Play");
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
    $("play").setAttribute("aria-label", "Pause");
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
    if (archive) throw new Error("Start the local server to parse new data. This report is offline.");
    const res = await fetch("/api/" + path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ case: item, ...extra }),
    });
    if (!res.ok) throw new Error((await res.json()).error || "Replay failed");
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
      result.notes = "Replayed with the reference parser using the original input and baseline.";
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
      "Chunk #" + pad(n) + " / " + r().chunks,
      '<div class="preview"><p>Byte range [' +
        start +
        ", " +
        end +
        ") · " +
        bytes.length +
        " B · UTF-8</p><br>" +
        codeBlock("Raw text", new TextDecoder().decode(bytes)) +
        codeBlock("Hex", hex(bytes.subarray(0, 1024)) + (bytes.length > 1024 ? " …" : "")) +
        codeBlock(
          "Parser events",
          events.map((e) => e.kind + "  " + e.detail).join("\n") || "No tool output in this chunk",
        ) +
        "</div>",
      button("prevChunk", "Previous", "back") +
        button("nextChunk", "Next", "next") +
        button("cancel", "Done", "", "btn primary"),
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
      ">Ignore ID differences across requests</label>" +
      '<label><input type="checkbox" id="requireBaseline" ' +
      (flags.require_baseline ? "checked" : "") +
      ">Require a baseline</label></div>"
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
      full: "Single chunk",
      chars: "Fixed character count",
      bytes: "Fixed byte count",
      random: "Random byte count",
      cuts: "Custom byte offsets",
    };
    const inputs =
      '<div class="form-grid">' +
      (recorded
        ? '<div class="notice wide">This recording uses fixed chunk boundaries from ' +
          esc(r().engine) +
          " " +
          esc(r().version) +
          ". Replay uses the reference parser with the recorded input and non-streaming baseline. The original recording stays in the library.</div>"
        : "") +
      '<label class="wide">Parser<select class="field" id="parser">' +
      option("native", "StreamCheck · Reference parser", parser) +
      (!isWire()
        ? option("single", "Simulate dropping later calls in a chunk", parser)
        : r().protocol === "ollama"
          ? option("merge", "Simulate merging all calls", parser)
          : "") +
      "</select></label>" +
      '<label>Chunk strategy<select class="field" id="strategy">' +
      Object.entries(modes)
        .map(([v, l]) => option(v, l, mode))
        .join("") +
      "</select></label>" +
      '<label id="widthLabel"><span id="widthName">Characters per chunk</span><input class="field" id="width" type="number" min="1" max="2147483647" value="' +
      esc(num || 8) +
      '"></label>' +
      '<label id="seedLabel">Random seed<input class="field" id="seed" type="number" min="0" max="2147483647" value="' +
      esc(seed || 42) +
      '"></label>' +
      '<label class="wide" id="cutsLabel">Split points · zero-based byte offsets<textarea class="field" rows="3" id="cuts" placeholder="e.g. 6, 18, 42">' +
      esc((c().cuts || []).join(", ")) +
      "</textarea></label>" +
      checkOptions(c().reproduction) +
      '<p class="wide hint">Input size · ' +
      r().bytes +
      " bytes. Character widths count Unicode code points. Byte offsets can split a UTF-8 character. Token boundaries may differ.</p></div>";
    modal(
      "Replay settings",
      inputs,
      (canShrink ? button("shrink", "Minimize", "sliders", "btn first") : "") +
        button("edit", "Edit input", "edit") +
        button("apply", "Apply and replay", "play", "btn primary"),
    );
    function sync() {
      const v = $("strategy").value;
      $("widthLabel").hidden = ["full", "cuts"].includes(v);
      $("widthName").textContent =
        { random: "Maximum bytes", chars: "Characters per chunk", bytes: "Bytes per chunk" }[v] || "";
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
        if (item.parser !== "native")
          item.notes = "This local simulation shows how chunk boundaries affect parsing.";
        install(await post("analyze", item), true);
        toast("Parsed " + countLabel(r().chunks, "chunk"));
      }),
    );
    on("shrink", () =>
      task(async () => {
        const before = r().chunks;
        const result = await post("minimize", c());
        install(result.entry, true);
        toast(
          "Same diagnosis · " +
            before +
            " → " +
            countLabel(r().chunks, "chunk") +
            " · " +
            countLabel(result.trials, "trial"),
        );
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
      "xLAM chunk experiment",
      "<p>Each run uses a fresh vLLM v0.34.0 parser and the same 57-byte input. Select a number to replay the recorded deltas.</p>" +
        '<div class="experiment-switch"><button id="widths">Fixed widths</button><button id="splits">Single splits</button></div>' +
        '<div id="experimentStats"></div><div id="experimentGrid"></div>' +
        '<div class="experiment-key"><span><i></i>Passed</span><span><i></i>Invalid JSON</span><span><i></i>No arguments</span></div><p id="experimentHint"></p>',
      (archive ? "" : button("referenceMatrix", "Compare reference parser", "grid", "btn first")) +
        button("cancel", "Close"),
    );
    function show(mode) {
      const fixed = mode === "widths";
      for (const field of ["widths", "splits"]) $(field).classList.toggle("active", mode === field);
      const runs = data.experiment.filter((row) => row.spec.startsWith("chars:") === fixed);
      const passed = runs.filter((row) => row.entry.report.ok).length;
      $("experimentStats").textContent =
        runs.length + " runs  ·  " + passed + " passed  ·  " + (runs.length - passed) + " failed";
      $("experimentHint").textContent = fixed
        ? "Each number is a character count per chunk. Model token counts may differ."
        : "Each number is the first chunk’s length in bytes. Select 0 to send the entire input at once.";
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
            (fixed ? "Width " : "Split at byte ") +
            width +
            " · " +
            (entry.report.ok ? "Passed" : entry.report.findings[0].code);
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
      "Test chunking",
      '<div class="notice">' +
        (recorded
          ? "The recording has fixed boundaries. These tests run the reference parser on the same input against the recorded non-streaming baseline."
          : "Compare six chunk strategies on the same input. Select any row to replay it.") +
        '</div><div id="matrixList" class="matrix">Checking…</div>',
      button("cancel", "Close"),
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
            countLabel(result.chunks, "chunk") +
            "</span><span>" +
            countLabel(result.actual.length, "call") +
            '</span><span class="status ' +
            (result.ok ? "" : "failed") +
            '">' +
            ico(result.ok ? "check" : "fail") +
            (result.ok ? "Passed" : "Failed") +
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
      'Choose or drop a file <span class="hint">.case.json · .sse · .ndjson · .txt · .json</span></button>' +
      '<input type="file" id="file" hidden>' +
      '<label>Case name<input class="field" maxlength="200" id="caseName" placeholder="Local case" value="' +
      esc(initial?.name || "") +
      '"></label>' +
      '<label>Input format<select class="field" id="format">' +
      Object.entries({
        auto: "Auto-detect",
        sse: "SSE",
        ndjson: "NDJSON",
        json: "Tool call JSON",
        mistral: "Mistral array",
        hermes: "Hermes tags",
      })
        .map(([v, l]) => option(v, l, initial?.format || "auto"))
        .join("") +
      "</select></label>" +
      '<label class="wide">Raw model output or stream<textarea spellcheck="false" class="field" rows="6" id="raw" placeholder="Paste raw output, SSE events or a complete .case.json file"></textarea></label>' +
      '<label class="wide">Non-streaming baseline (optional)<textarea class="field" spellcheck="false" rows="3" id="expect" placeholder="Paste a non-streaming response or an array of expected calls"></textarea></label>' +
      checkOptions(initial?.reproduction) +
      '<p class="wide hint">Inputs stay on this computer. Limit 512 KiB per input. Reloading clears imports. Add a baseline to detect calls omitted upstream.</p></div>';
    modal(
      edit ? "Edit input" : "Import data",
      fields,
      button("sample", "Use sample", "braces", "text-link first") +
        button("cancel", "Cancel") +
        button("run", "Check input", "play", "btn primary"),
    );
    let optionsChanged = false;
    $("ignoreIds").onchange = $("requireBaseline").onchange = () => {
      optionsChanged = true;
    };
    let original = initial?.input,
      originalB64 = initial?.input_b64;
    $("raw").value = original ?? (originalB64 ? "[Binary input · original bytes preserved]" : "");
    $("expect").value = initial?.expected ? pretty(initial.expected) : "";
    $("raw").oninput = () => {
      original = undefined;
      originalB64 = null;
    };
    async function loadFile(file) {
      if (!file) return;
      if (file.size > 16 * 1024 * 1024) throw new Error("File exceeds 16 MiB");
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
        if (body.length > 512 * 1024) throw new Error("Binary input exceeds 512 KiB");
        let str = "";
        for (let i = 0; i < body.length; i += 8192) str += String.fromCharCode(...body.subarray(i, i + 8192));
        originalB64 = btoa(str);
        original = undefined;
        $("raw").value = "[Binary input · original bytes preserved]";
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
        '[TOOL_CALLS] [{"name":"get_weather","arguments":{"city":"London"}},{"name":"get_weather","arguments":{"city":"Chicago"}}]';
      $("raw").oninput();
      $("caseName").value = "Weather sample";
      $("format").value = "auto";
      $("expect").value = "";
    });
    on("run", () =>
      task(async () => {
        const raw = original ?? $("raw").value;
        if (!originalB64 && !raw.trim()) throw new Error("Paste an input or choose a file.");
        const name = $("caseName").value.trim() || "Local case " + (data.imported + 1);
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
          throw new Error("Invalid case file. Expected JSON with the streamcheck/1 schema.");
        }
        const expectedText = $("expect").value.trim();
        const next = await post("analyze", item, {
          ...(item === null ? { caseText: raw } : {}),
          ...(item !== null || optionsChanged ? { options: readOptions() } : {}),
          ...(expectedText ? { expectedText } : {}),
        });
        install(next, edit);
        toast("Replay complete · " + countLabel(r().chunks, "chunk"));
      }),
    );
  }

  function help() {
    modal(
      "User guide",
      "<h3>Read the timeline</h3><p>Pick a case. Bar height shows relative chunk size. Teal marks tool output and red marks a finding. Long inputs group neighboring chunks. Click, drag or use the arrow keys to inspect one chunk.</p>" +
        "<h3>Track a missing call</h3><p>StreamCheck pairs calls by choice and tool index. Expand a row to compare names, IDs and arguments. A missing call may only become certain at the end of the stream. The marker shows when the loss became observable.</p>" +
        "<h3>Know the source</h3><p>Recordings capture specific parser or SDK versions in isolation. Protocol fixtures exercise event formats. Simulations deliberately drop or merge calls to show how boundaries affect output.</p>" +
        (archive
          ? "<h3>Using an offline report</h3><p>Replay events and export cases here. To edit inputs or change chunk boundaries, run <code>python3 -m streamcheck ui --open</code> from the project folder.</p>"
          : "<h3>Check your own data</h3><p>Import raw model text or a complete response stream. Include an independent non-streaming response to detect calls that never reached the client.</p>") +
        "<h3>Keyboard shortcuts</h3><p><kbd>Space</kbd> Play or pause &nbsp; <kbd>←</kbd> <kbd>→</kbd> Step &nbsp; <kbd>" +
        searchKey +
        "</kbd> Search &nbsp; <kbd>Esc</kbd> Close</p>" +
        "<h3>Before you share</h3><p>Cases and reports include raw inputs, outputs and arguments. Remove credentials and personal data before sharing.</p>",
      button("cancel", "Got it", "", "btn primary"),
    );
  }
  function peersDialog(entries) {
    const sameCuts = entries.every((e) => JSON.stringify(e.report.ends) === JSON.stringify(r().ends));
    const info = sameCuts
      ? "These runs share the same input, chunk boundaries and baseline. Compare the calls produced by each version."
      : "These runs share the same input and baseline. Their chunk boundaries differ, which can change the result.";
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
          countLabel(row.chunks, "chunk") +
          " · " +
          row.actual.length +
          " / " +
          row.expected.length +
          " calls</small>" +
          (code ? "<code>" + esc(code) + "</code>" : "") +
          '</span><span class="status ' +
          (row.ok ? "" : "failed") +
          '">' +
          ico(row.ok ? "check" : "fail") +
          (row.ok ? "Passed" : "Failed") +
          "</span>" +
          ico("right") +
          "</button>"
        );
      })
      .join("");
    modal(
      "Compare runs",
      '<div class="notice">' + info + '</div><div class="peers">' + list + "</div>",
      button("cancel", "Close"),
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
      "Case notes",
      "<h3>" +
        esc(report.name) +
        "</h3><p>" +
        esc(c().notes || "Imported in this session.") +
        "</p><h3>Run details</h3><p>" +
        esc(report.engine) +
        " " +
        esc(report.version) +
        " · " +
        esc(report.protocol || report.format) +
        " · " +
        esc(specLabel(report.strategy)) +
        "</p><h3>Baseline</h3><p>" +
        esc(oracle[report.oracle]) +
        '</p><h3>Input SHA-256</h3><p class="mono">' +
        esc(report.sha256) +
        "</p>" +
        (c().recording
          ? "<h3>Scope</h3><p>This replay uses recorded names and argument deltas for this input, parser version and chunk plan. It covers the parser in isolation.</p>"
          : ""),
      button("cancel", "Close"),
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
    if (!dataset.entries.length) throw new Error("No replays available.");
    data.experiment = dataset.experiment;
    data.entries = dataset.entries;
    $("version").textContent = "v" + dataset.version;
    if (archive) {
      $("mode").textContent = "Offline report";
      for (const id of ["import", "configure", "exportHtml"]) $(id).hidden = true;
    }
    bind();
    choose(data.entries[0]);
  }
  init().catch((e) => {
    $("loading").hidden = false;
    $("loading").textContent = "Could not load cases · " + e.message;
    console.error(e);
  });
})();
