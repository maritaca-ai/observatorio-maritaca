"use strict";
function renderS5Page() {
  const en = i18n.language === "en";
  return `<section class="s5-page" translate="no"><header><h1>S5</h1><p>${en
    ? "S5 xhigh, Luna 6 max, Haiku 5.5 max and DS V4.1 Flash 1017 max: scores, costs and protocols."
    : "S5 xhigh, Luna 6 max, Haiku 5.5 max e DS V4.1 Flash 1017 max: scores, custos e protocolos."}</p><p>${en
    ? 'S5 Nano is a separate model. <a href="#inicio">Open S5 Nano and open-model evaluations →</a>'
    : 'S5 Nano é outro modelo. <a href="#inicio">Ver avaliações do S5 Nano e dos modelos abertos →</a>'}</p></header>${S5Benchmarks.render(S5Comparison, i18n.language)}</section>`;
}
