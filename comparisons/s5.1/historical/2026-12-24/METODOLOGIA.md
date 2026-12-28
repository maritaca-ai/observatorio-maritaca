> Edição arquivada. Os comandos e links desta página correspondem ao [commit de origem](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1). [Voltar aos 16 benchmarks](../../README.md)

# S5.1 · Metodologia do Observatório

[English](#english) · [Resultados originais e reprodução](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/README.md)

A tabela do Observatório incorpora custos de ferramentas e retestes desde 26 de dezembro de 2026. Os [resultados de 24 de dezembro](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/results.json) preservam as notas originais e os custos de geração, sem ferramentas. O [verificador](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/verify.py) confere essa versão original.

## Como ler a tabela

O menor custo de cada linha aparece em **verde e negrito**. O símbolo ≈ indica uma estimativa e o traço (—) indica que não há resultado comparável. Links nas células identificam resultados de terceiros. As notas de programação da tabela vêm de avaliações anteriores. Para comparar modelos nas mesmas tarefas de programação, os gráficos usam a amostra comum auditada.

## Custo por mil tarefas

- **Tokens.** Para todos os modelos, aplicamos a tarifa de leitura de cache a 90% dos tokens de entrada e a tarifa normal aos outros 10%. Toda a saída, inclusive o raciocínio, usa a tarifa integral. Essa hipótese comum permite comparar os modelos e pode diferir do uso real de cache.
- **Buscas e leituras.** DRACO, ResearchRubrics e MARCA usam o Serper. Adotamos [US$ 0,30 por mil créditos no plano Ultimate](https://serper.dev/). Em DRACO e ResearchRubrics, somamos os créditos registrados. Reutilizar trechos em cache não gera nova cobrança. No MARCA, estimamos um crédito por busca e cerca de 3,05 por leitura, com base na média observada. O cálculo usa a média antes do arredondamento (3,0502979737783074).
- **Total.** Somamos ao custo de geração em dólares os créditos de busca e leitura multiplicados por US$ 0,0003. Dividimos pelo número de tarefas e multiplicamos por 1.000. A conversão para reais usa R$ 5,5501 por dólar. Juízes, usuário simulado e infraestrutura ficam fora da conta.

## Retestes de pesquisa profunda

O protocolo original permitia 100 chamadas de ferramentas por questão. Repetimos as questões que atingiram esse limite com até **5 chamadas em paralelo por turno e 200 no total**. Se o modelo solicitou mais de cinco em um turno ou esgotou as 200, repetimos a questão informando os limites no início e o saldo após cada turno. Para cada questão repetida, só a última execução entra na nota e no custo, mesmo quando a nota diminui. As demais questões mantêm o resultado original.

**ResearchRubrics em 26 de dezembro de 2026, às 11h25 de Brasília.** A última coluna é um subconjunto das questões repetidas.

| Modelo | Questões repetidas | Dessas, com aviso |
| --- | ---: | ---: |
| DeepSeek V4.1 Flash 1214 | 18 de 101 | 3 |
| S5 | 1 de 101 | 1 |
| Haiku 5.5 | 29 de 101 | 6 |

## English

[Original results and reproduction instructions](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/README.md)

The Observatory table includes tool costs and retests as of December 26, 2026. The [December 24 results](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/results.json) retain the original scores and generation costs without tools. The [verification script](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/verify.py) checks that original release.

### Reading the table

The lowest cost in each row appears in **bold green**. The ≈ symbol marks an estimate. A dash (—) means no comparable result is available. Links in cells identify third-party results. The table uses earlier coding evaluations. The charts compare models on the same audited subset of coding tasks.

### Cost per 1,000 tasks

- **Tokens.** For every model, we price 90% of input tokens at the cache-read rate and 10% at the regular rate. We charge all output tokens, including reasoning, at the full output rate. This common assumption may differ from actual cache usage.
- **Searches and page reads.** DRACO, ResearchRubrics and MARCA use Serper at the [Ultimate rate of US$0.30 per 1,000 credits](https://serper.dev/). For DRACO and ResearchRubrics, we count recorded credits without charging again for cached excerpts. For MARCA, we estimate one credit per search and about 3.05 per page read, using the unrounded observed average of 3.0502979737783074.
- **Total.** We add US$0.0003 per search or page-read credit to generation costs in USD, divide by the task count and multiply by 1,000. We use BRL 5.5501 per USD. We exclude judges, simulated users and infrastructure.

### Deep research retests

The original protocol allowed 100 tool calls per question. We reran questions that reached that limit with up to **5 parallel calls per turn and 200 calls in total**. If a model requested more than five calls in a turn or used all 200, we reran the question with both limits stated at the start and the remaining budget after each turn. Only the last run counts toward the score and cost, even when the score drops. All other questions keep their original results.

**ResearchRubrics as of December 26, 2026, at 11:25 a.m. Brasília time.** The last column is a subset of the rerun questions.

| Model | Questions rerun | Of these, with notice |
| --- | ---: | ---: |
| DeepSeek V4.1 Flash 1214 | 18 of 101 | 3 |
| S5 | 1 of 101 | 1 |
| Haiku 5.5 | 29 of 101 | 6 |
