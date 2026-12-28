"use strict";
const get = (id) => document.getElementById(id);
const data = JSON.parse(get("payload").textContent);
const cfg = data.config;
const local = cfg.environment === "local";
const mode = local ? "Local MPI on one host" : "Docker Compose";
const label = (p) =>
  p +
  (local
    ? p === 1
      ? " process"
      : " processes"
    : p === 1
      ? " container"
      : " containers");
const int = (n) => Number(n).toLocaleString("en-US");
const fixed = (n, d = 2) => Number(n).toFixed(d);
const fmt = {
  median_s: (x) => fixed(x, 4) + " s",
  speedup: (x) => fixed(x) + "×",
  efficiency_pct: (x) => fixed(x, 1) + "%",
  images_per_s: (x) => fixed(x, 1),
  brightness: (x) => fixed(x, 1),
  edge_percent: (x) => fixed(x, 2) + "%",
  images: int,
};
const colors = ["#8197a3", "#28729a", "#007767"];
const n = () => +get("batch").value;
const groupRows = () => data.groups[n()].slice(0, -1);
const active = () => data.summary.filter((row) => row.images === n());
let ranks = 4;

function put(id, value) {
  get(id).textContent = value;
}
function options(id, pairs) {
  get(id).replaceChildren(
    ...pairs.map(([value, caption]) => new Option(caption, String(value))),
  );
}
function stat(caption, value) {
  return (
    "<div><small>" + caption + "</small><strong>" + value + "</strong></div>"
  );
}
function tableRow(values) {
  return "<tr>" + values.map((v) => "<td>" + v + "</td>").join("") + "</tr>";
}
function bar(title, value, width, color) {
  return (
    '<div class="barrow"><span>' +
    title +
    '</span><div class="track"><i style="width:' +
    width +
    "%;background:" +
    color +
    '"></i></div><b>' +
    value +
    "</b></div>"
  );
}

function performancePanel() {
  const rows = active();
  const best = rows.reduce((a, b) => (a.median_s <= b.median_s ? a : b));
  const metric = get("measure").value;
  const titles = {
    median_s: "Median batch time",
    speedup: "Speedup over one worker",
    efficiency_pct: "Parallel efficiency",
    images_per_s: "Throughput in images per second",
  };
  put("measureTitle", titles[metric]);
  get("stats").innerHTML =
    stat("Fastest setup", label(best.workers)) +
    stat("Best median time", fixed(best.median_s, 4) + " s") +
    stat("Best speedup", fmt.speedup(best.speedup)) +
    stat("Files checked per trial", int(n()));
  const max = Math.max(...rows.map((row) => row[metric]));
  get("bars").innerHTML = rows
    .map((r, i) =>
      bar(
        label(r.workers),
        fmt[metric](r[metric]),
        (100 * r[metric]) / max,
        colors[i],
      ),
    )
    .join("");
  const diff = 100 * (1 - rows[2].median_s / rows[0].median_s);
  const compared = diff >= 0 ? "shorter" : "longer";
  put(
    "takeaway",
    "For " +
      int(n()) +
      " images, the median time with " +
      label(4) +
      " was " +
      fixed(Math.abs(diff), 1) +
      "% " +
      compared +
      " than with " +
      label(1) +
      ". " +
      (metric === "median_s"
        ? "A shorter bar means less time."
        : "A longer bar means a higher value."),
  );
  put(
    "timing",
    cfg.repeats +
      (cfg.repeats === 1 ? " timed trial" : " timed trials") +
      " per setup after one warmup. The range spans the minimum and maximum times.",
  );
  get("values").innerHTML = rows
    .map((r) =>
      tableRow([
        label(r.workers),
        fixed(r.min_s, 4) + " – " + fixed(r.max_s, 4),
        fixed(r.median_s, 4),
        fmt.speedup(r.speedup),
        fmt.efficiency_pct(r.efficiency_pct),
        fmt.images_per_s(r.images_per_s),
      ]),
    )
    .join("");
}

function imagePanel() {
  const ex = data.samples[+get("sample").value];
  const names = [
    "01  Resized",
    "02  Grayscale",
    "03  Gaussian blur",
    "04  Sobel response",
    "05  Edge mask",
  ];
  get("stages").innerHTML = ex.stages
    .map(
      (src, i) =>
        '<figure><img src="' +
        src +
        '" alt="' +
        names[i] +
        '"><figcaption>' +
        names[i] +
        "</figcaption></figure>",
    )
    .join("");
  put(
    "file",
    ex.file +
      "   /   " +
      cfg.side +
      " × " +
      cfg.side +
      " px   /   Example from the " +
      int(Math.max(...cfg.sizes)) +
      " image batch",
  );
  put(
    "mapNote",
    int(ex.edge) +
      " of " +
      int(ex.pixels) +
      " pixels have a Sobel response above " +
      cfg.threshold +
      ". This photo has " +
      fixed((100 * ex.edge) / ex.pixels) +
      "% edge pixels and mean brightness " +
      fixed(ex.gray / ex.pixels, 1) +
      " on a scale from 0 to 255.",
  );
  get("emit").innerHTML =
    stat("Category key", ex.category) +
    stat("Images", 1) +
    stat("Pixels", int(ex.pixels)) +
    stat("Grayscale sum", int(ex.gray)) +
    stat("Edge pixels", int(ex.edge));
}

function reducePanel() {
  const key = get("key").value;
  const totals = groupRows().find((r) => r.category === key);
  const parts = data.contributions.filter(
    (r) => +r.images === n() && +r.workers === ranks && r.category === key,
  );
  const times = data.times.filter(
    (t) => +t.images === n() && +t.workers === ranks && +t.trial === 1,
  );
  document
    .querySelectorAll("[data-rank]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(+b.dataset.rank === ranks)),
    );
  get("lanes").innerHTML = parts
    .map(
      (part, i) =>
        "<div><b>Rank " +
        part.rank +
        "</b><span>" +
        int(times[i].assigned) +
        " photos assigned</span><strong>" +
        int(part.assigned) +
        " in this category</strong><span>" +
        int(part.edge_pixels) +
        " edge pixels</span><span>" +
        int(part.gray_sum) +
        " grayscale sum</span></div>",
    )
    .join("");
  get("aggregate").innerHTML =
    stat("Photos in category", int(totals.images)) +
    stat("Total edge pixels", int(totals.edge_pixels)) +
    stat("Edge density", fmt.edge_percent(totals.edge_percent)) +
    stat("Mean brightness", fmt.brightness(totals.brightness));
  put(
    "equation",
    "Edge count for " +
      key +
      " · " +
      parts.map((part) => int(part.edge_pixels)).join(" + ") +
      " = " +
      int(totals.edge_pixels) +
      ". Divide by " +
      int(totals.pixels) +
      " pixels to obtain " +
      fmt.edge_percent(totals.edge_percent) +
      ".",
  );
  const maxTime = Math.max(...times.map((t) => +t.elapsed_s));
  const phaseColors = ["#c97727", "#007767", "#4174a8"];
  const stages = ["scatter_s", "map_s", "reduce_wait_s"];
  get("workers").innerHTML = times
    .map(
      (t) =>
        '<div class="barrow"><span>Rank ' +
        t.rank +
        '</span><div class="track">' +
        stages
          .map(
            (s, i) =>
              '<i style="width:' +
              (100 * t[s]) / maxTime +
              "%;background:" +
              phaseColors[i] +
              '"></i>',
          )
          .join("") +
        "</div><b>" +
        fixed(t.elapsed_s, 4) +
        " s</b></div>",
    )
    .join("");
  get("phases").innerHTML = times
    .map((t) =>
      tableRow([
        t.rank,
        int(t.assigned),
        ...stages.map((s) => fixed(t[s] * 1000, 3)),
      ]),
    )
    .join("");
}

function categoryPanel() {
  const metric = get("quantity").value;
  const rows = groupRows().sort((a, b) => +b[metric] - a[metric]);
  const max = +rows[0][metric] || 1;
  get("categories").innerHTML = rows
    .map((r) =>
      bar(
        r.category,
        fmt[metric](r[metric]),
        (r[metric] * 100) / max,
        "#007767",
      ),
    )
    .join("");
  const all = data.groups[n()].at(-1);
  put(
    "catNote",
    "Across " +
      int(all.images) +
      " photos, " +
      fmt.edge_percent(all.edge_percent) +
      " of pixels passed the edge threshold. The mean brightness was " +
      fmt.brightness(all.brightness) +
      ". Only categories present in this batch are shown.",
  );
}

function chooseBatch() {
  const previous = get("key").value || "Church";
  options(
    "key",
    groupRows().map((r) => [r.category, r.category]),
  );
  if (groupRows().some((r) => r.category === previous))
    get("key").value = previous;
  performancePanel();
  reducePanel();
  categoryPanel();
}
function tab(id) {
  document.querySelectorAll("[data-tab]").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.dataset.tab === id));
    get(b.dataset.tab).hidden = b.dataset.tab !== id;
  });
  get("batches").hidden = id === "map";
}

put(
  "source",
  mode + "   /   " + (cfg.mode === "demo" ? "Small demo" : "Benchmark"),
);
put(
  "description",
  (cfg.label ? cfg.label + "   ·   " : "") +
    (local
      ? "Measure Docker and cloud performance separately."
      : "Each container runs one MPI process."),
);
put(
  "setting",
  cfg.side +
    " × " +
    cfg.side +
    " pixels   /   Edge threshold > " +
    cfg.threshold,
);
put(
  "method",
  mode +
    "   ·   " +
    cfg.started_utc.substring(0, 10) +
    " UTC   ·   All file and category checks passed",
);
put(
  "detail",
  "Time includes path distribution, file reads, image processing, output fingerprints, category reduction and final synchronization. It excludes setup, the post-run comparison and chart generation.",
);
options(
  "batch",
  cfg.sizes.map((x) => [x, int(x)]),
);
get("batch").value = String(Math.max(...cfg.sizes));
options(
  "sample",
  data.samples.map((s, i) => [i, s.category]),
);
get("sample").value = String(
  Math.max(
    0,
    data.samples.findIndex((s) => s.category === "Church"),
  ),
);
for (const count of cfg.workers) {
  const button = document.createElement("button");
  button.textContent = label(count);
  button.dataset.rank = count;
  button.onclick = () => {
    ranks = count;
    reducePanel();
  };
  get("ranks").append(button);
}
get("batch").onchange = chooseBatch;
get("quantity").onchange = categoryPanel;
get("sample").onchange = imagePanel;
get("measure").onchange = performancePanel;
get("key").onchange = reducePanel;
document
  .querySelectorAll("[data-tab]")
  .forEach((b) => (b.onclick = () => tab(b.dataset.tab)));
chooseBatch();
imagePanel();
tab(
  ["run", "map", "reduce", "data"].includes(location.hash.slice(1))
    ? location.hash.slice(1)
    : "run",
);
