// Data Story charts (DESIGN.md "ধাপ ১২–১৩"). Data comes from /api/story/<chart>/; colours and fonts from
// plotly_theme.js (CSS variables, no hex here). Without JS or Plotly the server-rendered tables still work.
(function () {
  const theme = window.newslensPlotly;
  if (!window.Plotly || !theme) return;  // the "could not load" text stays in each chart box

  const fmt = (n) => n.toLocaleString("en-US");
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const box = (name) => document.querySelector(`[data-chart="${name}"]`);
  const layout = (extra) => theme.layout(extra);  // dragmode off, colours and fonts: plotly_theme.js
  const LEGEND_ON_TOP = { orientation: "h", x: 0, xanchor: "left", y: 1.02, yanchor: "bottom" };  // never over the axis labels

  function draw(name, traces, extra) {
    const el = box(name);
    if (!el) return;
    const fallback = el.querySelector(".story-chart-fallback");
    if (fallback) fallback.remove();
    Plotly.react(el, traces, layout(extra), theme.config);
  }

  async function load(name, query) {
    const response = await fetch(`/api/story/${name}/` + (query ? "?" + query : ""), { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error(`${name}: ${response.status}`);
    return response.json();
  }

  // --- Contrast: pick white or ink text for a heatmap cell (DESIGN.md: text contrast >= 4.5 where possible) ---
  const rgb = (hex) => {  // the built CSS may shorten a 6-digit hex colour to 3 digits
    let h = hex.trim().replace("#", "");
    if (h.length === 3) h = [...h].map((c) => c + c).join("");
    return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  };
  const luminance = (c) => {
    const [r, g, b] = c.map((v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const contrast = (a, b) => { const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x); return (hi + 0.05) / (lo + 0.05); };
  const mix = (from, to, t) => from.map((v, i) => Math.round(v + (to[i] - v) * t));  // same sRGB blend as the colour scale

  // --- Category Balance: all splits together, a donut. The numbers come added up from the server (json_script). ---
  function categoryBalance() {
    const data = document.getElementById("category-balance-data");
    if (!box("category-balance") || !data) return;
    const d = JSON.parse(data.textContent);
    const rows = d.categories.slice().reverse();  // the legend's order, clockwise from 12 o'clock (as in the mockup)
    draw("category-balance", [{
      type: "pie", hole: 0.727, sort: false, direction: "clockwise", rotation: 0, textinfo: "none",
      labels: rows.map((r) => r.category), values: rows.map((r) => r.count),
      customdata: rows.map((r) => [fmt(r.count), r.percent]),
      marker: { colors: rows.map((r) => theme.categoryColor(r.category)) },
      hovertemplate: "%{label}: %{customdata[0][0]} articles (%{customdata[0][1]}%)<extra></extra>",
    }], {
      showlegend: false, margin: { t: 0, r: 0, b: 0, l: 0 },
      annotations: [  // the real total in the middle, not the mockup's "~25% per class"
        { text: fmt(d.articles), x: 0.5, y: 0.56, xref: "paper", yref: "paper", showarrow: false,
          font: { size: 23, weight: 600, color: theme.token("--color-base-content") } },
        { text: "articles", x: 0.5, y: 0.38, xref: "paper", yref: "paper", showarrow: false,
          font: { size: 14, color: theme.token("--muted") } },
      ],
    });
  }

  // --- 2. Class Distribution: 100% stacked bars, one segment per category (mockup sizes, DESIGN.md U.11) ---
  function categoryCounts(d) {
    const splits = d.rows.map((r) => cap(r.split));
    const small = { size: 10 };
    const traces = d.categories.map((cat, i) => ({
      type: "bar", name: cat, x: splits, y: d.rows.map((r) => r.percent[i]),
      customdata: d.rows.map((r) => fmt(r.counts[i])),
      marker: { color: theme.categoryColor(cat) },
      hovertemplate: `%{x}<br>${cat}: %{y}% (%{customdata} articles)<extra></extra>`,
    }));
    draw("category-counts", traces, {  // the legend is in the card's head (HTML)
      barmode: "stack", bargap: 0.28, showlegend: false, margin: { t: 17, r: 0, b: 28, l: 49 },
      xaxis: { tickfont: small },
      yaxis: { range: [0, 100], tickvals: [0, 25, 50, 75, 100], ticksuffix: "%", tickfont: small },
    });
  }

  // --- 3. Article length histogram ---
  function articleLengths(d) {
    const el = box("article-length-bins");
    const color = d.category ? theme.categoryColor(d.category) : theme.token("--color-primary");
    const shapes = [], annotations = [];
    if (d.max_len < d.max) {
      shapes.push({ type: "line", x0: d.max_len, x1: d.max_len, yref: "paper", y0: 0, y1: 1,
                    line: { color: theme.token("--color-base-content"), dash: "dash", width: 2 } });
      annotations.push({ x: d.max_len, yref: "paper", y: 1, xanchor: "left", yanchor: "top", showarrow: false,
                         text: `The model reads<br>the first ${d.max_len} words`, align: "left", bgcolor: theme.token("--color-base-100") });
    }
    draw("article-length-bins", [{
      type: "bar", x: d.bins.map((b) => b.start + d.bin / 2), y: d.bins.map((b) => b.count), width: d.bin,
      customdata: d.bins.map((b) => `${fmt(b.start)}–${fmt(b.end)}`),
      marker: { color: color, line: { color: theme.token("--color-base-100"), width: 1 } },
      hovertemplate: "%{customdata} words: %{y:,} articles<extra></extra>",
    }], {
      shapes: shapes, annotations: annotations, bargap: 0,
      xaxis: { range: [0, d.max], title: { text: "Words in the article" } },
      yaxis: { rangemode: "tozero", title: { text: "Articles" } },
    });
    el.closest("section").querySelector("[data-length-summary]").textContent =
      `${d.over_max_len_percent}% of these articles are longer than ${d.max_len} words.`;
    el.closest("section").querySelector("[data-length-over]").textContent =
      `${fmt(d.over_max)} articles with ${fmt(d.max)} or more words are not shown.`;
    fillRows(el.closest("section").querySelector("[data-length-rows]"),
      d.bins.map((b) => ({ attr: "data-bin", cells: [`${fmt(b.start)}–${fmt(b.end)}`, fmt(b.count)] }))
        .concat([{ attr: "data-over", cells: [`${fmt(d.max)} or more (not shown)`, fmt(d.over_max)] }]));
  }

  // --- 4. Top words: horizontal bars, largest at the top ---
  function topWords(d) {
    const words = d.words.slice().reverse();  // Plotly draws the first bar at the bottom
    draw("top-words", [{
      type: "bar", orientation: "h", y: words.map((w) => w.word), x: words.map((w) => w.count),
      marker: { color: theme.categoryColor(d.category) },
      hovertemplate: "%{y}: %{x:,}<extra></extra>",
    }], {
      margin: { t: 24, r: 16, b: 48, l: 16 },
      xaxis: { rangemode: "tozero", title: { text: "Times in training articles" } },
      yaxis: { automargin: true, tickfont: { size: 14 } },
    });
    fillRows(box("top-words").closest("section").querySelector("[data-word-rows]"),
      d.words.map((w) => ({ attr: "data-word", cells: [w.word, fmt(w.count)], lang: "bn" })));
  }

  // --- 5. Confusion matrix: row percent, white -> primary ---
  function confusionMatrix(d) {
    const light = rgb(theme.token("--color-base-100")), dark = rgb(theme.token("--color-primary"));
    const white = theme.token("--color-primary-content"), ink = theme.token("--color-base-content");
    const annotations = [];
    d.row_percent.forEach((row, r) => row.forEach((pct, c) => {
      const cell = mix(light, dark, pct / 100);
      const useWhite = contrast(rgb(white), cell) > contrast(rgb(ink), cell);
      annotations.push({ x: d.categories[c], y: d.categories[r], text: `${pct}%`, showarrow: false,
                         font: { color: useWhite ? white : ink, size: 12 } });
    }));
    draw("confusion-matrix", [{
      type: "heatmap", x: d.categories, y: d.categories, z: d.row_percent, zmin: 0, zmax: 100,
      colorscale: [[0, theme.token("--color-base-100")], [1, theme.token("--color-primary")]], showscale: false,
      customdata: d.counts.map((row) => row.map(fmt)), xgap: 1, ygap: 1,
      hovertemplate: "True: %{y}<br>Predicted: %{x}<br>%{z}% (%{customdata} articles)<extra></extra>",
    }], {
      annotations: annotations,
      xaxis: { title: { text: "Predicted category" }, automargin: true, gridcolor: "rgba(0,0,0,0)" },
      yaxis: { title: { text: "True category" }, automargin: true, autorange: "reversed", gridcolor: "rgba(0,0,0,0)" },
    });
  }

  // --- 6. Precision, recall, F1: dot plot, three symbols, one colour ---
  function categoryScores(d) {
    const cats = d.categories.map((c) => c.category), ink = theme.token("--color-base-content");
    const metrics = [["precision", "Precision", "circle-open"], ["recall", "Recall", "square-open"], ["f1", "F1", "diamond"]];
    draw("category-scores", metrics.map(([key, label, symbol]) => ({
      type: "scatter", mode: "markers", name: label, y: cats, x: d.categories.map((c) => c[key]),
      marker: { symbol: symbol, size: 11, color: ink, line: { color: ink, width: 2 } },
      hovertemplate: `%{y}<br>${label}: %{x:.3f}<extra></extra>`,
    })), {
      legend: LEGEND_ON_TOP,
      xaxis: { range: [0.5, 1.0], title: { text: "Score (axis starts at 0.5)" } },
      yaxis: { automargin: true, autorange: "reversed" },
    });
  }

  // --- 7. LSTM and Logistic Regression: grouped bars from 0 ---
  function modelComparison(d) {
    const groups = ["Test accuracy", `Fresh accuracy<br>(${d.fresh_articles} articles)`];
    const colors = { lstm: theme.token("--color-primary"), lr: theme.token("--muted") };
    draw("model-comparison", d.models.map((m) => {
      const values = [m.test_accuracy_percent, m.fresh_accuracy_percent];
      return {
        type: "bar", name: m.name, x: groups, y: values, text: values.map((v) => `${v}%`),
        textposition: "inside", insidetextanchor: "end", textangle: 0, textfont: { color: theme.token("--color-primary-content") },
        marker: { color: colors[m.kind] }, hovertemplate: `${m.name}<br>%{x}: %{y}%<extra></extra>`,
      };
    }), {
      barmode: "group", legend: LEGEND_ON_TOP, xaxis: { tickangle: 0 },
      yaxis: { range: [0, 100], ticksuffix: "%", title: { text: "Accuracy" } },
    });
  }

  // Table rows built with textContent only (never innerHTML).
  function fillRows(tbody, rows) {
    tbody.replaceChildren(...rows.map((row) => {
      const tr = document.createElement("tr");
      tr.setAttribute(row.attr, "");
      row.cells.forEach((text, i) => {
        const td = document.createElement("td");
        td.textContent = text;
        td.className = i === 0 ? "tabular-nums" : "text-right tabular-nums";
        if (i === 0 && row.lang) td.lang = row.lang;
        tr.append(td);
      });
      return tr;
    }));
  }

  // --- The two forms: redraw without reloading, keep the URL shareable ---
  const DRAW = { "article-length-bins": articleLengths, "top-words": topWords };
  document.querySelectorAll("[data-story-form]").forEach((form) => {
    const name = form.dataset.storyForm;
    form.querySelector("[data-apply]").hidden = true;  // with JS a change redraws at once
    const status = document.createElement("p");
    status.className = "text-muted mt-2";
    status.setAttribute("role", "status");
    form.after(status);
    const apiQuery = () => new URLSearchParams(
      [...form.querySelectorAll("select[data-api]")].filter((s) => s.value !== "").map((s) => [s.dataset.api, s.value])).toString();
    form.addEventListener("change", async () => {
      const url = new URL(location.href);
      form.querySelectorAll("select").forEach((s) => (s.value ? url.searchParams.set(s.name, s.value) : url.searchParams.delete(s.name)));
      url.hash = form.getAttribute("action");
      history.replaceState(null, "", url);
      form.closest("section").querySelectorAll("[data-unknown]").forEach((p) => p.remove());  // the choice is valid now
      try {
        DRAW[name](await load(name, apiQuery()));
        status.textContent = "";
      } catch (error) {
        status.textContent = "The chart could not be updated.";
      }
    });
    form.addEventListener("submit", (e) => { e.preventDefault(); form.dispatchEvent(new Event("change")); });
    load(name, apiQuery()).then(DRAW[name]).catch(() => {});
  });

  // Only the charts on this page (the Model Card has chart 7 only).
  const CHARTS = { "category-counts": categoryCounts, "confusion-matrix": confusionMatrix,
                   "category-scores": categoryScores, "model-comparison": modelComparison };
  Object.entries(CHARTS).forEach(([name, drawChart]) => {
    if (box(name)) load(name).then(drawChart).catch(() => {});
  });
  categoryBalance();
})();
