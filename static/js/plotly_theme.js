// Plotly colours and fonts read from the CSS variables in app.css (no hex colours here). Charts come in step 13.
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
  function layout(extra) {
    var grid = token("--color-base-300");
    return Object.assign({
      font: { family: token("--font-body"), color: token("--color-base-content") },
      paper_bgcolor: token("--color-base-100"),
      plot_bgcolor: token("--color-base-100"),
      xaxis: { gridcolor: grid, linecolor: grid },
      yaxis: { gridcolor: grid, linecolor: grid },
      margin: { t: 24, r: 16, b: 48, l: 56 }
    }, extra || {});
  }
  return { token: token, categoryColor: categoryColor, layout: layout };
})();
