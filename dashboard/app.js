const $ = (id) => document.getElementById(id),
  set = (id, v) => ($(id).innerHTML = v);
const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const fmt = (n) => n.toLocaleString("en-US"),
  pct = (n, d) => (d ? ((100 * n) / d).toFixed(1) + "%" : "—"),
  avg = (a) => (a.length ? a.reduce((n, v) => n + Number(v), 0) / a.length : 0);
const uniq = (a) => [...new Set(a)],
  proper = (s) => s.replaceAll("_", " ").replace(/^./, (x) => x.toUpperCase());
const paths = [
  "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  "M4 19V9m8 10V4m8 15v-7",
  "M12 3l10 18H2L12 3zm0 6v5m0 3v.5",
  "M3 8l9-5 9 5-9 5z M3 12l9 5 9-5 M3 16l9 5 9-5",
  "M3 4h18v13H9l-6 4z M7 9h10M7 13h6",
  "M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3",
  "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  "M4 13l5 5L20 6",
  "M12 3a9 9 0 1 0 .01 0 M12 7v5l3 2",
  "M3 6h18M3 12h12M3 18h8",
];
const icon = (i) =>
  '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"><path d="' +
  paths[i] +
  '"/></svg>';
const titles = [
  "Overview",
  "Model metrics",
  "Error explorer",
  "Simulation",
  "Review queue",
  "Model registry",
];
const groups = {
  reserved: "Reserved briefs",
  regression: "Regression set",
  conversation: "Conversational",
  all: "All benchmarks",
};
const versions = { 7: "Phase 6", 6: "Phase 4–5" },
  labels = ["confirmed", "unclear", "missing"],
  colors = ["#08796f", "#ff9874", "#eab244", "#9caeb1"];
const dot = (c) => '<i class="dot" style="--c:' + c + '"></i>',
  tag = (t, cls = "") => '<span class="tag ' + cls + '">' + esc(t) + "</span>";
const btn = (text, action, cls = "") =>
  '<button class="' + cls + '" onclick="' + action + '">' + text + "</button>";
const card = (title, val, sub, ic) =>
  '<div class="card"><div class="row">' +
  title +
  icon(ic) +
  "</div><b>" +
  val +
  '</b><div class="muted">' +
  sub +
  "</div></div>";
const cards = (...c) => '<div class="cards">' + c.join("") + "</div>";
const title = (t, sub = "") =>
  "<h2>" + t + "</h2>" + (sub ? '<div class="note">' + sub + "</div>" : "");
const panel = (t, sub, body) =>
  '<section class="panel">' + title(t, sub) + body + "</section>";
const table = (headers, rows, cls = "") =>
  '<div class="scroll"><table class="' +
  cls +
  '"><thead><tr>' +
  headers.map((h) => "<th>" + h + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map(
      (r) =>
        "<tr>" +
        r
          .map(
            (x) =>
              '<td class="' +
              (String(x).length > 100 && !String(x).startsWith("<")
                ? "wrap"
                : "") +
              '">' +
              x +
              "</td>",
          )
          .join("") +
        "</tr>",
    )
    .join("") +
  "</tbody></table></div>";
const config = () => ({
  set: "reserved",
  cat: "All categories",
  v: 7,
  rating: "Any rating",
  lang: "All languages",
  basis: "Interactions",
  status: "All targets",
  review: "pending",
});
let s = config(),
  view = 0,
  page = 0,
  query = "",
  download = [],
  results = [],
  admin = null,
  key = "",
  busy = false;
Object.assign(window, {
  change,
  reset,
  exportCSV,
  inspect,
  decide,
  confirmOp,
  operate,
});
const hosted = /^https?:$/.test(location.protocol),
  local =
    hosted && ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
const select = (name, key, arr) =>
  "<label>" +
  name +
  '<select aria-label="' +
  name +
  '" onchange="change(\'' +
  key +
  "',this.value)\">" +
  Object.entries(
    Array.isArray(arr) ? Object.fromEntries(arr.map((x) => [x, x])) : arr,
  )
    .map(
      ([v, t]) =>
        "<option " +
        (String(s[key]) === v ? "selected" : "") +
        ' value="' +
        esc(v) +
        '">' +
        esc(t) +
        "</option>",
    )
    .join("") +
  "</select></label>";
function change(k, v) {
  s[k] = k === "v" ? Number(v) : v;
  page = 0;
  query = "";
  render();
}
function go(i) {
  view = i;
  page = 0;
  query = "";
  render();
  document
    .querySelector("nav .on")
    .scrollIntoView({ block: "nearest", inline: "nearest" });
  window.scrollTo(0, 0);
}
function reset() {
  s = config();
  go(view);
}
function show(html) {
  set("detail", html);
  if (!$("popup").open) $("popup").showModal();
}
function exportCSV() {
  const cell = (x) => {
    let v = String(x ?? "");
    if (/^[\s]*[=+@-]/.test(v)) v = "'" + v;
    return '"' + v.replaceAll('"', '""') + '"';
  };
  const blob = new Blob(
    ["\ufeff" + download.map((r) => r.map(cell).join(",")).join("\r\n")],
    { type: "text/csv;charset=utf-8" },
  );
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "BriefReady-" + titles[view].replaceAll(" ", "-") + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const pass = (rows, v) => rows.filter((r) => r[v] === r[4]).length;
function meter(name, n, max, value, action = "") {
  const body =
    '<span class="measure">' +
    esc(name) +
    '</span><div class="meter"><i style="width:' +
    (max ? (100 * n) / max : 0) +
    '%"></i></div><b>' +
    value +
    "</b>";
  return action
    ? btn(body, action, "line chartbtn")
    : '<div class="line">' + body + "</div>";
}
function overview(a) {
  let n = a.length,
    k = s.v,
    score = pass(a, k),
    prev = pass(a, 6),
    next = pass(a, 7),
    totals = [0, 0, 0, 0],
    data = {};
  for (const r of a) {
    data[r[1]] ??= 0;
    data[r[1]] += Number(r[k] === r[4]);
  }
  Object.values(data).forEach((i) => totals[3 - i]++);
  const times = a
    .filter((r) => r[4] === "confirmed" && r[k + 4])
    .map((r) => +r[k + 4])
    .sort((a, b) => a - b);
  const med = times.length
    ? (times[Math.floor((times.length - 1) / 2)] +
        times[Math.floor(times.length / 2)]) /
      2
    : 0;
  let at = 0;
  const stops = totals
    .map((x, i) => {
      let start = at;
      at += (300 * x) / n;
      return colors[i] + " " + start + "% " + at + "%";
    })
    .join(",");
  const ring =
    '<div class="ring" style="background:conic-gradient(' +
    stops +
    ')"><div class="hole"><b>' +
    pct(totals[0], n / 3) +
    '</b><span class="muted">All three passed</span></div></div>' +
    totals
      .map(
        (t, i) =>
          '<div class="line"><span>' +
          dot(colors[i]) +
          ["Three passed", "Two passed", "One passed", "None passed"][i] +
          "</span><b>" +
          fmt(t) +
          "</b><em>" +
          pct(t, n / 3) +
          "</em></div>",
      )
      .join("");
  const styles = [
    "Tentative",
    "Visual",
    "Budget",
    "Deadline",
    "Hinglish",
    "Cost conflict",
    "Date conflict",
    "Scope",
    "Priority",
    "Comparison",
  ];
  const byStyle = s.set === "reserved";
  const names = byStyle ? styles : labels.map(proper);
  const series = names.map((name, i) => {
    const part = a.filter((r) =>
      byStyle ? DATA.styles[r[1]] === i : r[4] === labels[i],
    );
    return [name, pass(part, 6), pass(part, 7), part.length];
  });
  window.chart = series;
  const bars =
    '<div class="legend"><span>' +
    dot("#ff9874") +
    "Phase 4–5</span><span>" +
    dot(colors[0]) +
    'Phase 6</span></div><div class="plot">' +
    [0, 25, 50, 75, 100]
      .map(
        (t) =>
          '<div class="grid" style="bottom:' +
          t +
          '%"><span>' +
          t +
          "%</span></div>",
      )
      .join("") +
    '<div class="groups">' +
    series
      .map(
        ([name, x, y, d], i) =>
          '<button class="bar" aria-label="' +
          name +
          " " +
          pct(x, d) +
          " to " +
          pct(y, d) +
          '" onmouseenter="highlight(' +
          i +
          ')" onfocus="highlight(' +
          i +
          ')" onclick="highlight(' +
          i +
          ')"><i style="height:' +
          (100 * x) / d +
          '%"></i><i style="height:' +
          (100 * y) / d +
          '%"></i><span>' +
          (byStyle
            ? [
                "Maybe",
                "Visual",
                "Budget",
                "Time",
                "Mixed",
                "Cost ±",
                "Date ±",
                "Scope",
                "Priority",
                "Similar",
              ][i]
            : name) +
          "</span></button>",
      )
      .join("") +
    '</div></div><div id="readout" class="readout"></div>';
  const split = labels.map((l) => {
    let g = a.filter((r) => r[4] === l),
      x = pass(g, 6),
      y = pass(g, 7);
    return [
      proper(l),
      fmt(g.length),
      pct(x, g.length),
      pct(y, g.length),
      '<b class="accent">' +
        (((y - x) * 100) / g.length).toFixed(1) +
        " pp</b>",
      fmt(g.length - pass(g, k)),
    ];
  });
  return (
    cards(
      card(
        "Check pass rate",
        pct(score, n),
        fmt(score) + " of " + fmt(n) + " checks",
        7,
      ),
      card("Briefs evaluated", fmt(n / 3), "3 targets per brief", 3),
      card(
        "Failed checks",
        fmt(n - score),
        versions[k] + " · " + pct(n - score, n),
        2,
      ),
      card(
        "Median latency",
        med ? med.toFixed(2) + " ms" : "—",
        times.length
          ? fmt(times.length) + " timed briefs"
          : "No timing recorded",
        8,
      ),
    ) +
    '<div class="layout">' +
    panel(
      "Performance by " + (byStyle ? "scenario" : "target"),
      "Pass rate across both pipeline versions",
      bars,
    ) +
    panel(
      "Brief outcomes",
      versions[k] + " · " + fmt(n / 3) + " briefs",
      ring,
    ) +
    "</div>" +
    '<section class="panel"><div class="row">' +
    title(
      "Target breakdown",
      "Phase 6 gained " +
        ((100 * (next - prev)) / n).toFixed(1) +
        " percentage points overall.",
    ) +
    btn("Explore errors →", "go(2)", "flat") +
    "</div>" +
    table(
      [
        "Target",
        "Checks",
        "Phase 4–5",
        "Phase 6",
        "Change",
        "Failed · " + versions[k],
      ],
      split,
    ) +
    "</section>"
  );
}
function highlight(i) {
  const [name, x, y, d] = window.chart[i];
  document
    .querySelectorAll(".bar")
    .forEach((el, j) => el.classList.toggle("selected", i === j));
  set(
    "readout",
    "<b>" +
      name +
      "</b> &nbsp; " +
      pct(x, d) +
      " → " +
      pct(y, d) +
      " &nbsp; · &nbsp; " +
      y +
      " / " +
      d +
      " passed in Phase 6",
  );
}
function metrics(a) {
  const idx = s.v + 2,
    ys = a.map((r) => r[4]),
    pred = a.map((r) => r[idx]);
  const matrix = labels.map((l) =>
    labels.map((m) => a.filter((r) => r[4] === l && r[idx] === m).length),
  );
  const scores = labels.map((l, i) => {
    const tp = matrix[i][i],
      p = tp / (pred.filter((x) => x === l).length || 1),
      r = tp / ys.filter((x) => x === l).length;
    return [p, r, p + r ? (2 * p * r) / (p + r) : 0];
  });
  const macro = [0, 1, 2].map((i) => avg(scores.map((t) => t[i])));
  return (
    cards(
      card(
        "Accuracy",
        pct(pass(a, idx), a.length),
        "Reference evidence supplied",
        7,
      ),
      ...macro.map((m, i) =>
        card(
          ["Precision", "Recall", "F1 score"][i],
          m.toFixed(3),
          "Macro average",
          1,
        ),
      ),
    ) +
    '<div class="pair">' +
    panel(
      "Confusion matrix",
      "Rows are expected labels. Columns are predictions.",
      table(
        ["Actual ↓", ...labels],
        matrix.map((r, i) => [
          proper(labels[i]),
          ...r.map(
            (n, j) =>
              '<div style="padding:14px 4px;border-radius:6px;background:rgba(' +
              (i === j ? "42,170,142," : "235,104,61,") +
              (0.05 + (0.45 * n) / (a.length / 3)) +
              ')">' +
              n +
              "</div>",
          ),
        ]),
        "matrix",
      ),
    ) +
    panel(
      "Per-class scores",
      versions[s.v] + " · supplied-target classification",
      table(
        ["Class", "Precision", "Recall", "F1"],
        scores.map((r, i) => [
          proper(labels[i]),
          ...r.map((n) => n.toFixed(3)),
        ]),
      ),
    ) +
    "</div>" +
    panel(
      "Where extraction matters",
      "The model gets the reference text in this test. The full pipeline must first locate it in the brief.",
      [6, 7]
        .map(
          (k) =>
            '<h3 class="spaced">' +
            versions[k] +
            "</h3>" +
            meter(
              "Supplied target",
              pass(a, k + 2),
              a.length,
              pct(pass(a, k + 2), a.length),
            ) +
            meter(
              "Full pipeline",
              pass(a, k),
              a.length,
              pct(pass(a, k), a.length),
            ),
        )
        .join(""),
    )
  );
}
function listErrors(a) {
  const bad = a.filter((r) => r[s.v] !== r[4]);
  return (
    '<div class="pair">' +
    panel(
      "Failed checks",
      versions[s.v] + " · select a target to filter",
      labels
        .map((l) => {
          const n = bad.filter((r) => r[4] === l).length;
          return meter(
            proper(l),
            n,
            bad.length,
            fmt(n),
            "change('status','" + l + "')",
          );
        })
        .join(""),
    ) +
    panel(
      "Failure type",
      "Unmatched means no qualifying full evidence span or field.",
      meter(
        "Unmatched",
        bad.filter((r) => r[s.v] === "unmatched").length,
        bad.length,
        fmt(bad.filter((r) => r[s.v] === "unmatched").length),
      ) +
        meter(
          "Different label",
          bad.filter((r) => r[s.v] !== "unmatched").length,
          bad.length,
          fmt(bad.filter((r) => r[s.v] !== "unmatched").length),
        ),
    ) +
    "</div>" +
    '<section class="panel">' +
    title("Evidence review") +
    '<div class="tools"><input type="search" placeholder="Search by brief, phrase or ID" aria-label="Search errors" oninput="query=this.value;page=0;errors()" value="' +
    esc(query) +
    '">' +
    select("Target", "status", ["All targets", ...labels]) +
    '</div><div id="errors"></div></section>'
  );
}
function errors() {
  results = window.activeRows.filter(
    (r) =>
      r[s.v] !== r[4] &&
      (s.status === "All targets" || s.status === r[4]) &&
      r.slice(1, 6).join(" ").toLowerCase().includes(query.toLowerCase()),
  );
  download = [fields, ...results];
  const start = page * 8;
  set(
    "errors",
    (results.length
      ? table(
          ["ID", "Category", "Expected", "Evidence", "Result", ""],
          results
            .slice(start, start + 8)
            .map((r, i) => [
              r[1],
              r[2],
              proper(r[4]),
              esc(r[5].slice(0, 48)),
              tag(r[s.v], "bad"),
              btn("Inspect →", "inspect(" + (start + i) + ")", "flat"),
            ]),
        )
      : '<div class="empty">No failed checks match these filters.</div>') +
      '<div class="row spaced"><span class="muted">' +
      (results.length ? start + 1 : 0) +
      "–" +
      Math.min(start + 8, results.length) +
      " of " +
      fmt(results.length) +
      '</span><div><button onclick="page--;errors()" ' +
      (!page ? "disabled" : "") +
      '>Previous</button> <button onclick="page++;errors()" ' +
      (start + 8 >= results.length ? "disabled" : "") +
      ">Next</button></div></div>",
  );
}
function inspect(i) {
  const r = results[i];
  show(
    title(r[1] + " · " + r[2]) +
      '<p class="quote">' +
      esc(r[3]).replace(esc(r[5]), "<mark>" + esc(r[5]) + "</mark>") +
      "</p><p>Expected " +
      tag(r[4]) +
      " for <b>" +
      esc(r[5]) +
      "</b></p>" +
      [6, 7]
        .map(
          (k) =>
            "<p>" +
            versions[k] +
            " " +
            tag(r[k], r[k] === r[4] ? "good" : "bad") +
            '</p><p class="muted">' +
            esc(r[k + 6] || "No matching quote") +
            "</p>",
        )
        .join(""),
  );
}
function simulation() {
  const rows = DATA.tasks.filter(
    (r) =>
      (s.cat === "All categories" || r[4] === s.cat) &&
      (s.rating === "Any rating" || r[7] === s.rating) &&
      (s.lang === "All languages" || r[5] === s.lang) &&
      (s.basis === "Interactions" || r[11] === "1"),
  );
  download = [
    [
      "task_id",
      "username",
      "session_id",
      "brief_id",
      "category",
      "language",
      "style",
      "automated_rating",
      "clarity",
      "latency_ms",
      "checks_passed",
      "occurrence",
      "persona",
    ],
    ...rows,
  ];
  if (!rows.length)
    return panel(
      "No matching simulation rows",
      "Try a different combination of filters.",
      btn("Clear filters", "reset()"),
    );
  function breakdown(i, keys) {
    return keys
      .map((k) => {
        let n = rows.filter((r) => r[i] === k).length;
        return meter(
          i === 7 ? k + " stars" : proper(k),
          n,
          rows.length,
          fmt(n) + " · " + pct(n, rows.length),
        );
      })
      .join("");
  }
  return (
    cards(
      card(
        "Automated rating",
        avg(rows.map((r) => r[7])).toFixed(2) + " / 5",
        "Rule-based score",
        7,
      ),
      card(
        "Tasks",
        fmt(rows.length),
        fmt(uniq(rows.map((r) => r[3])).length) + " distinct briefs",
        3,
      ),
      card(
        "Simulated users",
        fmt(uniq(rows.map((r) => r[1])).length),
        fmt(uniq(rows.map((r) => r[2])).length) + " sessions",
        4,
      ),
      card(
        "Mean clarity",
        avg(rows.map((r) => r[8])).toFixed(1),
        "Out of 100",
        1,
      ),
    ) +
    '<div class="pair">' +
    panel(
      "Rating distribution",
      "All selected missing-field checks passed.",
      breakdown(7, ["5", "4", "3", "2", "1"]),
    ) +
    panel(
      "Project categories",
      "Task volume in this selection",
      breakdown(4, categories.slice(1)),
    ) +
    "</div>" +
    '<div class="pair">' +
    panel(
      "Request styles",
      "Task volume by primary challenge",
      breakdown(6, uniq(rows.map((r) => r[6]))),
    ) +
    panel(
      "Language and personas",
      "Counts reflect task assignments.",
      breakdown(5, ["English", "Hinglish"]) +
        '<h3 class="spaced">Simulated roles</h3>' +
        breakdown(12, uniq(rows.map((r) => r[12]))),
    ) +
    "</div>"
  );
}
const fields = [
  "dataset",
  "brief_id",
  "category",
  "request",
  "expected",
  "target",
  "before_final",
  "after_final",
  "before_reference_model",
  "after_reference_model",
  "before_ms",
  "after_ms",
  "before_quote",
  "after_quote",
];
const categories = ["All categories", ...uniq(DATA.tasks.map((r) => r[4]))];
function gate() {
  return panel(
    "Private workspace",
    local
      ? "Enter the operator key configured on this local backend. The key stays in memory."
      : "Review actions require the locally running clone. This snapshot contains no private submissions.",
    local
      ? '<form class="tools" onsubmit="event.preventDefault();connect()"><input id="key" type="password" required autocomplete="off" placeholder="Operator key" aria-label="Operator key"><button class="primary">Unlock</button></form><div role="status" id="auth"></div>'
      : "",
  );
}
function review() {
  if (!admin) return gate();
  const activity = admin.activity;
  const rows = admin.reviews.filter((r) => r.state === s.review);
  return (
    cards(
      ...["pending", "approved", "rejected"].map((k, i) =>
        card(
          proper(k),
          fmt(admin.reviews.filter((r) => r.state === k).length),
          "Corrections",
          i,
        ),
      ),
      card(
        "Server ratings",
        fmt(admin.stats.totalReviews),
        admin.stats.totalReviews
          ? admin.stats.avgRating.toFixed(2) + " average"
          : "No ratings yet",
        4,
      ),
    ) +
    panel(
      "Local server activity",
      "API calls since counters were enabled. Traffic can include tests. No request text is saved by these counters.",
      table(
        ["Type", "Calls", "Mean clarity"],
        ["analysis", "recheck"].map((k) => [
          proper(k),
          fmt(activity[k]?.calls || 0),
          activity[k] ? activity[k].clarity.toFixed(1) : "—",
        ]),
      ),
    ) +
    '<div class="spaced"></div>' +
    panel(
      "Submitted corrections",
      "Select an item to inspect the request and supporting evidence.",
      '<div class="tools">' +
        select("Decision", "review", ["pending", "approved", "rejected"]) +
        "</div>" +
        (rows.length
          ? table(
              ["Received", "Evidence", "Original", "Proposal", ""],
              rows.map((r) => [
                esc(r.created.slice(0, 10)),
                esc(r.quote.slice(0, 44)),
                esc(r.original),
                tag(r.corrected),
                btn("Review", "decide(" + admin.reviews.indexOf(r) + ")"),
              ]),
            )
          : '<div class="empty">No ' +
            s.review +
            " corrections. Submit one from the Verdict tab.</div>"),
    )
  );
}
function registry() {
  const t = DATA.trial;
  let info = panel(
    "Phase 7 training trial",
    "Archived synthetic demonstration · separate from the local registry",
    table(
      ["Model", "Correct", "Macro F1", "False confirmations"],
      [t.before, t.after].map((r, i) => [
        i ? "Candidate" : "Phase 6",
        fmt(r.correct) + " / " + fmt(r.pairs),
        r.macro_f1.toFixed(6),
        r.false_confirmations,
      ]),
    ) +
      "<p>" +
      tag("Baseline retained") +
      " The candidate tied the existing verifier after two test corrections.</p>",
  );
  if (!admin) return info + '<div class="spaced">' + gate() + "</div>";
  return (
    panel(
      "Model selection",
      "Changes apply after restarting the Python server.",
      "<p>Running &nbsp; " +
        tag(admin.running.slice(0, 12)) +
        " &nbsp; Selected &nbsp; " +
        tag(admin.selected.slice(0, 12)) +
        '</p><div class="tools">' +
        btn("Train candidate", "confirmOp('train')", "primary") +
        btn("Restore Phase 6", "confirmOp('rollback')", "danger") +
        "</div>",
    ) +
    '<div class="spaced">' +
    panel(
      "Training history",
      "Local candidates only. Promotion requires a higher macro F1 without fewer correct labels or more false confirmations.",
      admin.runs.length
        ? table(
            ["Run", "Date", "F1 before → after", "Selection"],
            admin.runs.map((r, i) => [
              esc(r.run.slice(0, 10)),
              esc(r.created.slice(0, 10)),
              r.before.macro_f1.toFixed(5) +
                " → " +
                r.after.macro_f1.toFixed(5),
              r.checkpoint === admin.selected
                ? tag("Selected", "good")
                : r.eligible && r.parent === admin.selected
                  ? btn("Promote", "confirmOp('promote'," + i + ")")
                  : tag(r.eligible ? "Stale" : "Retained"),
            ]),
          )
        : '<p class="empty">No local candidates yet.</p>',
    ) +
    '</div><div class="spaced">' +
    info +
    "</div>"
  );
}
async function api(path, body) {
  const resp = await fetch("/api/operator/" + path, {
    method: body ? "POST" : "GET",
    cache: "no-store",
    headers: { "X-BriefReady-Key": key, "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!resp.ok) {
    let j = await resp.json().catch(() => ({}));
    throw Error(
      typeof j.detail === "string" && resp.status === 422
        ? j.detail
        : "Check the operator key and local server.",
    );
  }
  return resp.json();
}
async function connect() {
  if ($("key")) key = $("key").value;
  const attempt = key;
  try {
    const result = await api("state");
    if (key === attempt) {
      admin = result;
      render();
    }
  } catch (e) {
    lock();
    if ($("auth")) $("auth").textContent = e.message;
  }
}
function lock() {
  key = "";
  admin = null;
  $("popup").close();
  set("detail", "");
  render();
}
function decide(i) {
  const r = admin.reviews[i];
  show(
    title("Evidence review") +
      '<div class="quote">' +
      esc(r.request) +
      "</div><p><b>" +
      esc(r.quote) +
      "</b></p><p>" +
      tag(r.original) +
      " → " +
      tag(r.corrected, "good") +
      "</p><p>" +
      esc(r.reason) +
      '</p><p class="muted">Model ' +
      esc(r.model.slice(0, 12)) +
      " · " +
      esc(r.finding_id) +
      "</p>" +
      (r.state === "pending"
        ? '<label>Reviewer<input id="who" maxlength="90"></label><label>Decision reason<textarea id="why" maxlength="500"></textarea></label><div class="tools">' +
          btn(
            "Approve for training",
            "operate('approve'," + i + ")",
            "primary",
          ) +
          btn("Reject", "operate('reject'," + i + ")", "danger") +
          "</div>"
        : "<p>" + esc(r.reviewer) + " · " + esc(r.rationale) + "</p>") +
      '<div id="toast" role="status"></div>',
  );
}
function confirmOp(action, i = 0) {
  show(
    title(proper(action)) +
      "<p>" +
      {
        train:
          "Train on the base data and all approved corrections? This may take a minute. The running model will stay in place.",
        rollback:
          "Select the bundled Phase 6 model for the next server restart?",
        promote: "Select this eligible candidate for the next server restart?",
      }[action] +
      "</p>" +
      btn(
        "Confirm " + action,
        "operate('" + action + "'," + i + ")",
        "primary",
      ) +
      '<div id="toast" role="status"></div>',
  );
}
async function operate(action, i) {
  if (busy) return;
  const body = { action };
  if (["approve", "reject"].includes(action)) {
    Object.assign(body, {
      id: admin.reviews[i].id,
      reviewer: $("who").value.trim(),
      reason: $("why").value.trim(),
    });
    if (!body.reviewer || !body.reason) {
      $("toast").textContent = "Enter reviewer and reason.";
      return;
    }
  }
  if (action === "promote") body.id = admin.runs[i].run;
  busy = true;
  $("toast").textContent = "Working…";
  try {
    await api("action", body);
    $("popup").close();
    if (key) await connect();
  } catch (e) {
    if ($("toast")) $("toast").textContent = e.message;
  } finally {
    busy = false;
  }
}
function render() {
  set(
    "nav",
    titles
      .map(
        (t, i) =>
          (i === 0
            ? "<small>Analysis</small>"
            : i === 4
              ? "<small>Operations</small>"
              : "") + btn(icon(i) + t, "go(" + i + ")", i === view ? "on" : ""),
      )
      .join(""),
  );
  $("heading").textContent = view === 0 ? "Performance overview" : titles[view];
  $("source").textContent =
    view < 3
      ? "Synthetic benchmarks"
      : view === 3
        ? "Phase 4–5 · simulated activity"
        : admin
          ? "Local operator · private"
          : "Operator tools";
  set(
    "actions",
    view < 4
      ? btn(icon(6) + "Export CSV", "exportCSV()", "primary")
      : admin
        ? btn("Refresh", "connect()") + btn("Lock", "lock()", "primary")
        : "",
  );
  const cat = select("Category", "cat", categories);
  set(
    "toolbar",
    view < 4
      ? (view < 3
          ? (view === 1
              ? tag("Reserved briefs")
              : select("Dataset", "set", groups)) +
            cat +
            select("Version", "v", versions)
          : cat +
            select("Rating", "rating", [
              "Any rating",
              "5",
              "4",
              "3",
              "2",
              "1",
            ]) +
            select("Language", "lang", [
              "All languages",
              "English",
              "Hinglish",
            ]) +
            select("Count", "basis", ["Interactions", "Unique briefs"])) +
          btn("Reset filters", "reset()", "flat")
      : "",
  );
  let rows = DATA.probes.filter(
    (r) =>
      (view === 1 ? r[0] === "reserved" : s.set === "all" || r[0] === s.set) &&
      (s.cat === "All categories" || s.cat === r[2]),
  );
  window.activeRows = rows;
  download = [fields, ...rows];
  const content = [overview, metrics, listErrors, simulation, review, registry][
    view
  ](rows);
  set("content", content);
  if (view === 0) highlight(0);
  if (view === 2) errors();
  $("foot").textContent = [
    "One confirmed, one unclear and one missing target per brief. Results measure selected checks on synthetic examples. Phase 6 is the bundled Phase 7 model.",
    "Only reserved briefs have paired classifier predictions. This template-based test supplies the target text and cannot establish real-world accuracy.",
    "The shortest qualifying quote must contain the entire target. Partial matches can appear as unmatched.",
    "Fictional users and rubric scores from local pipeline calls. Unique briefs use the first occurrence. No human satisfaction ratings are included.",
    "Server ratings and consented corrections are separate. Review decisions are final.",
    "Only the local operator can select a model. A restart is required to load it.",
  ][view];
}
set(
  "waves",
  Array.from(
    { length: 21 },
    (_, i) =>
      '<path d="M-10 ' +
      (24 + i * 5) +
      " Q 46 " +
      (-23 + i * 6) +
      " 103 " +
      (53 + i * 3) +
      " T 240 " +
      (18 + i * 5) +
      '" stroke="#549895" stroke-width="1" fill="none"/>',
  ).join(""),
);
$("home").hidden = !hosted;
if (!hosted) $("home").remove();
window.addEventListener("pagehide", () => {
  if (admin) lock();
});
$("popup").addEventListener("close", () => set("detail", ""));
render();
