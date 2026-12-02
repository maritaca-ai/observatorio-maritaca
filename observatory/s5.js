"use strict";
function renderS5Page() {
  const en = i18n.language === "en";
  return `<section class="s5-page" translate="no"><header><h1>S5</h1><p>${en
    ? "S5 xhigh, Luna 6 max, Haiku 5.5 max and DS V4.1 Flash 1017 max: scores, costs and protocols."
    : "S5 xhigh, Luna 6 max, Haiku 5.5 max e DS V4.1 Flash 1017 max: scores, custos e protocolos."}</p></header>${S5Benchmarks.render(S5Comparison, i18n.language)}</section>`;
}
