"use strict";
const S51 = (() => {
  const repository = "https://github.com/maritaca-ai/observatorio-maritaca";
  const sources = {
    ms:"https://microsoft.ai/news/introducing-mai-code-2-and-mai-code-2-flash/",
    ds:"https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/resolve/main/assets/dsv41_pareto.png",
    methodology: repository + "/blob/main/comparisons/s5.1/METODOLOGIA.md",
  };
  const names = {deepswe:"DeepSWE v1.1",swev:"SWE-bench Verified",tb21:"Terminal-Bench 2.1",draco:"DRACO",researchrubrics:"ResearchRubrics",tau3:"Tau 3",apex11:"APEX-Agents v1.1",oab_bench_full:"OAB",magis_bench:"Magis-Bench",prosa_pt:"Prosa-PT",bluex_v2:"BLUEX v2",marca_public:"MARCA",broverbs:"BRoverbs",conduta_bench:"CondutaBench",enem_vl:"ENEM-VL",enade_qa:"ENADE-QA"};
  const benchmarkTypes = {
    deepswe: ["Engenharia de software", "Software engineering"],
    swev: ["Resolução de issues no GitHub", "Resolving GitHub issues"],
    tb21: ["77 de 89 tarefas", "77 of 89 tasks"],
    draco: ["Pesquisa multidisciplinar", "Cross-domain research"],
    researchrubrics: ["Pesquisa aprofundada", "In-depth web research"],
    tau3: ["Uso de ferramentas em vários turnos", "Multi-turn tool use"],
    apex11: ["Tarefas profissionais com várias ferramentas", "Professional tasks across applications"],
    oab_bench_full: ["Exame da Ordem", "Bar exam"],
    magis_bench: ["Concurso da magistratura", "Judicial exams"],
    prosa_pt: ["Diálogos em português", "Portuguese conversations"],
    bluex_v2: ["Vestibulares", "College entrance exams"],
    marca_public: ["Busca bilíngue na web", "Bilingual web search"],
    broverbs: ["Provérbios brasileiros", "Brazilian proverbs"],
    conduta_bench: ["Conduta clínica", "Clinical decision-making"],
    enem_vl: ["Prova do ensino médio", "High school exam"],
    enade_qa: ["Prova de ciências da saúde", "Health sciences exam"],
  };
  const profiles = {
    s51: ["S5.1", "xhigh"],
    s5: ["S5", "xhigh"],
    luna: ["Luna 6", "max"],
    haiku: ["Haiku 5.5", "max"],
    ds1214: ["DS V4.1", "Flash 1214 · max"],
  };

  const agentic = ["apex11", "tau3"];

  function apexNote(data, language) {
    const row = data.rows.apex11;
    if (!row) return "";
    const en = language === "en";
    const done = row.s51.completed;
    const partial = done < row.n
      ? (en ? ` S5.1 is provisional (${done} of ${row.n} tasks).`
            : ` O resultado do S5.1 é parcial (${done} de ${row.n} tarefas).`)
      : "";
    const source = en
      ? "For APEX-Agents v1.1, we used Mercor’s mean scores for Luna, Haiku and DeepSeek. We estimated their costs from 24 tasks, using peak rates for DeepSeek."
      : "No APEX-Agents v1.1, usamos as notas médias da Mercor para Luna, Haiku e DeepSeek. Estimamos os custos desses modelos com base em 24 tarefas, com tarifa de pico para o DeepSeek.";
    return source + partial;
  }

  function markup(data, language) {
    const en = language === "en";
    const t = (pt, english) => en ? english : pt;
    const cells = {};
    for (const [id, row] of Object.entries(data.rows)) {
      cells[id] = {};
      for (const key of Object.keys(profiles)) {
        const item = row[key];
        if (item?.status || !Number.isFinite(item?.score)) continue;
        cells[id][key] = {
          score: item.score,
          context: item.variant || (item.scored && item.scored < row.n ? t("Parcial", "Partial") : null),
          cost: {cache90_brl_per_1000: item.cost},
          web: item.web,
          estimated: item.estimated,
          approx: item.approx,
          source: item.source,
          digits: item.approx ? 0 : item.source ? 1 : 2,
        };
      }
    }
    const research = ["draco", "researchrubrics"];
    const portuguese = S5Benchmarks.groups.find(([title]) => title === "PT-BR");
    const table = S5Benchmarks.render({
      cacheShare: data.cacheShare,
      webPricing: data.webPricing,
      fx_brl_per_usd: data.fx,
      cells,
    }, language, {
      title: "S5.1",
      tableClass: "s51-results",
      digits: 2,
      profiles,
      groups: [
        [t("Pesquisa profunda", "Deep research"), research],
        [t("Programação", "Coding"), ["deepswe", "swev", "tb21"]],
        ["Agentic English", agentic],
        portuguese,
      ],
      names,
      kinds: Object.fromEntries(Object.entries(benchmarkTypes).map(([id, labels]) => [id, t(...labels)])),
      sources: {
        ms: {url: sources.ms, label: "Microsoft AI"},
        ds: {url: sources.ds, label: "DeepSeek"},
      },
      notes: [
        t('Cada benchmark tem o mesmo peso na média.', 'Each benchmark has equal weight in the average.'),
        data.cacheShare === 0.9 && t('Consideramos 90% dos tokens de entrada em cache.', 'We assume 90% of input tokens are cached.'),
        data.webPricing && t('Os custos incluem buscas e leituras de páginas.', 'Costs include web searches and page reads.'),
        apexNote(data, language),
      ].filter(Boolean).join(' '),
      methodologyUrl: sources.methodology + (en ? "#english" : ""),
    });
    return `<section class="s5-page" translate="no"><header><h1>S5.1</h1></header><s51-curves lang="${en ? "en" : "pt-BR"}"></s51-curves>${table}</section>`;
  }

  return {markup, names, benchmarkTypes, agentic, apexNote};
})();
function renderS51Page(){
  return S51.markup(S51Data, i18n.language);
}
