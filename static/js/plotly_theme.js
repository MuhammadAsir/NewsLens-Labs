// Plotly colours and fonts read from the CSS variables in app.css (no hex colours here; DESIGN.md U.11).
// Chart heights stay in CSS (.story-chart 360px, -tall 480px); the toolbar is hidden and dragging is off.
window.newslensPlotly = (function () {
  function token(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }
  var CATEGORY_TOKENS = {
    "Business": "--cat-business", "Technology": "--cat-technology", "Crime": "--cat-crime",
    "Entertainment": "--cat-entertainment", "International Affairs": "--cat-international",
    "Sports": "--cat-sports", "Lifestyle": "--cat-lifestyle"
  };
  function categoryColor(category) {
    return token(CATEGORY_TOKENS[category]);
  }
  // One axis: the theme's lines and tick text, then the chart's own settings on top (tickfont merged, not replaced).
  function axis(own) {
    own = own || {};
    var line = token("--table-line");
    var result = Object.assign({ gridcolor: line, linecolor: line, zerolinecolor: line }, own);
    result.tickfont = Object.assign({ size: 12, color: token("--muted") }, own.tickfont);
    return result;
  }
  function layout(extra) {
    extra = extra || {};
    var result = Object.assign({
      font: { family: token("--font-body"), size: 12, color: token("--color-base-content") },
      paper_bgcolor: token("--color-base-100"),
      plot_bgcolor: token("--color-base-100"),
      hoverlabel: { font: { family: token("--font-body") } },
      dragmode: false,
      hovermode: "closest",
      margin: { t: 24, r: 16, b: 48, l: 56 }
    }, extra);
    result.xaxis = axis(extra.xaxis);
    result.yaxis = axis(extra.yaxis);
    return result;
  }
  var config = { displayModeBar: false, responsive: true };
  return { token: token, categoryColor: categoryColor, layout: layout, config: config };
})();
