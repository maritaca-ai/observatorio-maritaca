/* Shared static renderer for the documentation and Observatory S5 page. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.S5Benchmarks = factory();
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const escape = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  const groups = [
    ['Agentic English', ['draco', 'researchrubrics', 'tau3']],
    ['PT-BR', ['oab_bench_full', 'magis_bench', 'prosa_pt', 'bluex_v2', 'marca_public', 'broverbs', 'conduta_bench', 'enem_vl', 'enade_qa']],
  ];
  const profiles = {'s5-xhigh':['S5','xhigh'], 'luna6-max':['Luna 6','max'], 'haiku55-max':['Haiku 5.5','max'], 'ds41-max':['DS V4.1','Flash 1017 · max']};
  // Link to the benchmark authors, independently of the source of each score.
  const repositories = {
    draco: 'https://huggingface.co/datasets/perplexity-ai/draco',
    researchrubrics: 'https://github.com/scaleapi/researchrubrics',
    deepswe: 'https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea',
    swev: 'https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified',
    tb21: 'https://github.com/harbor-framework/terminal-bench-2-1',
    tau3: 'https://github.com/sierra-research/tau2-bench/tree/fc0055dc4e0a316c3f83133267fbd6faaa770992',
    apex11: 'https://huggingface.co/datasets/mercor/apex-agents',
    oab_bench_full: 'https://github.com/maritaca-ai/oab-bench',
    magis_bench: 'https://github.com/maritaca-ai/magis-bench',
    prosa_pt: 'https://github.com/maritaca-ai/Prosa',
    bluex_v2: 'https://github.com/TropicAI-Research/BLUEXv2',
    marca_public: 'https://github.com/maritaca-ai/MARCA',
    broverbs: 'https://huggingface.co/datasets/Tropic-AI/BRoverbs',
    conduta_bench: 'https://github.com/TropicAI-Research/CondutaBench',
    enem_vl: 'https://github.com/graphs4ai/enem-vl-code',
    enade_qa: 'https://github.com/H2IA/ENADE-QA',
  };
  function render(data, language = 'pt', options = {}) {
    const columns = options.profiles || profiles;
    const title = options.title || 'S5';
    const digits = options.digits ?? 1;
    const en = language === 'en';
    const t = (pt, english) => en ? english : pt;
    const format = (value, places = digits) => Number(value).toLocaleString(en ? 'en-US' : 'pt-BR', {minimumFractionDigits:places,maximumFractionDigits:places});
    const currency = en ? 'US$' : 'R$';
    const costValue = value => en ? value / data.fx_brl_per_usd : value;
    const cached = data.cacheShare === 0.9;
    const price = cell => cached ? cell?.cost?.cache90_brl_per_1000 : cell?.cost?.standard_uncached_brl_per_1000;
    const models = Object.keys(columns);
    const web = data.webPricing;
    const amount = (value, places = 2) => currency + ' ' + format(costValue(value), places);
    const webNote = web && !options.methodologyUrl ? `<p>${t(
      'DRACO, ResearchRubrics e MARCA usam o Serper para buscas e leituras de páginas. Os custos incluem ',
      'DRACO, ResearchRubrics and MARCA use Serper for searches and page reads. Costs include '
    )}<a href="${escape(web.source)}" target="_blank" rel="noopener noreferrer">US$ ${format(web.serperUsdPer1000,2)} ${t('por mil créditos','per 1,000 credits')} (Serper Ultimate)</a>. ${t(
      'Em DRACO e ResearchRubrics, contamos os créditos registrados, sem cobrar novamente pelos trechos em cache. No MARCA, estimamos um crédito por busca e ',
      'DRACO and ResearchRubrics use recorded credits. Cached excerpts incur no extra charge. For MARCA we estimate one credit per search and '
    )}${format(web.marcaCreditsPerRead,2)} ${t('por leitura, com base no consumo médio observado.','per read, based on observed average usage.')}</p>` : '';
    function costLabel(cell, cost, id, model) {
      const w = cell.web;
      const label = amount(cost, digits);
      if (!w) return `<span class="s5-cost" data-cost>${label}</span>`;
      const ref = 'breakdown-' + id + '-' + model;
      const parts = [['Tokens',w.tokens],[t('Buscas','Searches'),w.search],[t('Leituras','Reads'),w.read]];
      return `<span class="s5-price-detail"><span class="s5-cost" aria-describedby="${ref}" tabindex="0" data-cost>${label}</span><span class="s5-breakdown" id="${ref}" role="tooltip">
        <span>${t('Por mil tarefas','Per 1,000 tasks')}</span>
        ${parts.map(([name,v])=>`<span><span>${name}</span> <span>${amount(v)}</span></span>`).join('')}
      </span></span>`;
    }
    const rows = (options.groups || groups).map(([name, ids]) => `<tbody><tr class="s5-group"><th scope="rowgroup" colspan="${models.length+1}">${escape(name)}</th></tr>${ids.map(id => {
      const cells = data.cells[id];
      const benchmark = options.names?.[id] || (id === 'researchrubrics' ? 'ResearchRubrics' : id === 'tau3' ? 'Tau 3' : id === 'marca_public' ? 'MARCA' : data.benchmarks[id].name);
      const kind = options.kinds?.[id] || (['draco', 'researchrubrics'].includes(id) ? 'Deep research' : '');
      const url = repositories[id];
      const hint = t('Repositório oficial (abre em nova aba)', 'Official repository (opens in a new tab)');
      const label = url
        ? `<a class="s5-benchmark-link" href="${escape(url)}" target="_blank" rel="noopener noreferrer" title="${hint}">${escape(benchmark)}</a>`
        : escape(benchmark);
      return `<tr data-benchmark="${id}"><th scope="row">${label}${kind ? `<span class="s5-benchmark-kind">${escape(kind)}</span>` : ''}</th>${models.map(model => {
        const c = cells[model], cost = price(c);
        if (c?.pending) return '<td data-model="' + escape(model) + '"><small class="s51-context">' + escape(c.pending) + '</small></td>';
        if (!Number.isFinite(c?.score)) {
          return `<td data-model="${model}" aria-label="${t('Sem resultado comparável','No comparable result')}">—</td>`;
        }
        const score = (c.approx ? '≈ ' : '') + format(c.score, c.digits ?? digits);
        const scoreText = '<span class="s5-score" data-score>' + score + '</span>';
        const source = options.sources?.[c.source];
        const secondary = source
          ? `<span class="s5-cost"><a href="${escape(source.url)}" target="_blank" rel="noopener noreferrer">${escape(source.label)}</a></span>`
          : Number.isFinite(cost)
            ? costLabel(c, cost, id, model)
            : '';
        return `<td data-model="${model}"><div class="s5-result">${scoreText}${secondary}${c.context ? '<small class="s51-context">' + escape(c.context) + '</small>' : ''}</div></td>`;
      }).join('')}</tr>`;
    }).join('')}</tbody>`).join('');
    return `<section class="s5-benchmarks" translate="no" lang="${en ? 'en' : 'pt-BR'}" aria-label="${t('Benchmarks do '+escape(title),escape(title)+' benchmarks')}">
      <p class="s5-table-intro">${t('Todos os resultados','All results')}</p>
      <p class="s5-legend">${cached ? t('Nota de 0 a 100 · R$ por mil tarefas', 'Score from 0 to 100 · USD per 1,000 tasks') : t('Score: escala 0–100 · Custo: R$ por 1.000 perguntas ou tarefas.','Score: 0–100 scale · Cost: USD per 1,000 questions or tasks.')}</p>
      ${data.reproduction_url && !options.methodologyUrl ? `<p><a href="${escape(data.reproduction_url)}" target="_blank" rel="noopener noreferrer">${t('Código e reprodução','Code and reproduction')}</a></p>` : ''}
      <model-scroll-controls hidden>
        <span>${t("Deslize para ver mais modelos", "Swipe to see more models")}</span>
        <button type="button" aria-label="${t("Modelo anterior", "Previous model")}" disabled>
          <svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m15 6-6 6 6 6" /></svg>
        </button>
        <button type="button" aria-label="${t("Próximo modelo", "Next model")}">
          <svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m9 6 6 6-6 6" /></svg>
        </button>
      </model-scroll-controls>
      <div class="s5-table-scroll" role="region" tabindex="0" aria-label="${t('Tabela de scores e custos','Scores and costs table')}"><table aria-describedby="s5-notes"${options.tableClass ? ` class="${escape(options.tableClass)}"` : ''}><thead><tr><th scope="col">Benchmark</th>${models.map(id=>`<th scope="col"><span>${escape(columns[id][0])}</span><small>${escape(columns[id][1])}</small></th>`).join('')}</tr></thead>${rows}</table></div>
      ${options.methodologyUrl ? `<div class="s5-downloads">
        <div id="s5-notes" class="s5-notes">
          ${options.notes ? `<p>${escape(options.notes)}</p>` : ''}
          <a href="${escape(options.methodologyUrl)}" target="_blank" rel="noopener noreferrer">${t('Metodologia e custos no GitHub','Methodology and costs on GitHub')}</a>
        </div>
      </div>` : `
      <div id="s5-notes" class="s5-notes">${webNote}<p>${options.notes ? escape(options.notes) : cached ? t('Para todos os modelos, 90% da entrada usa a tarifa de leitura de cache e 10% a tarifa normal. A saída inclui raciocínio e usa a tarifa integral. Excluímos gravação de cache e descontos por horário e lote. No MARCA, seis chamadas do DeepSeek sem registro de tokens usam o custo médio das demais chamadas desse modelo no benchmark.', 'For every model, 90% of input is priced at the cache-read rate and 10% at the regular rate. Output includes reasoning at full price. Cache-write surcharges, time-of-day and batch discounts are excluded. Six DeepSeek calls on MARCA without token counts use the average cost of its other calls on this benchmark.') : t('Os custos incluem raciocínio e tentativas, com tarifas padrão, sem descontos de cache, horário ou Batch. Isso mantém a comparação independente do reaproveitamento de prompts, do momento da execução e dos descontos de cada provedor.','Costs include reasoning and retries at standard rates, without cache, time-of-day or Batch discounts. This keeps the comparison independent of prompt reuse, execution time and provider discounts.')}</p>
      </div>
      <div class="s5-downloads"><a href="${escape(data.reproduction_url)}" target="_blank" rel="noopener noreferrer">${t('Ver resultados no GitHub','View results on GitHub')}</a>
        </div>`}
    </section>`;
  }
  return {render, groups};
});
