"use strict";
function renderS5Page() {
  return `<section class="s5-page" translate="no"><header><h1>S5</h1></header>${S5Benchmarks.render(S5Comparison, i18n.language)}</section>`;
}
