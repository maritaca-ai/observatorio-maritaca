> Edição arquivada. Os comandos e links desta página correspondem ao [commit de origem](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1). [Voltar aos 16 benchmarks](../../README.md)

# S5.1 · resultados e reprodução

Resultados de 24 de dezembro de 2026. A tabela reúne 15 benchmarks e cinco modelos. Os custos desta edição cobrem a geração por mil tarefas com 90% dos tokens de entrada em cache. As notas vão até 100.

A [metodologia do Observatório](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/METODOLOGIA.md) explica como a tabela passou a incluir buscas, leituras de páginas e retestes em 26 de dezembro. [English](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/METODOLOGIA.md#english)

[Resultados e tarifas](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/results.json) · [Protocolos](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/protocols.json) · [Manifesto e hashes](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/manifest.json) · [Campanha anterior do S5](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/../s5/README.md)

Arquivos por modelo — [S5.1 xhigh](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/models/s51-xhigh.json), [S5 xhigh](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/models/s5-xhigh.json), [GPT-6 Luna max](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/models/luna6-max.json), [Claude Haiku 5.5 max](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/models/haiku55-max.json) e [DeepSeek V4.1 Flash 1214 max](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/models/ds41-1214-max.json).

## Resultados

| Benchmark | S5.1 | S5 | Luna | Haiku | DS 1214 | R$ por mil · S5.1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DeepSWE v1.1 | 61,95 | — | 59,60 † | 46,00 † | ≈ 83,00 † | 1.476,92 |
| SWE-bench Verified | 81,20 | 71,00 | — | — | — | ≈ 255,40 |
| Terminal-Bench 2.1 | 78,70 | 62,90 | 69,30 † | 73,40 † | — | ≈ 391,40 |
| DRACO | 73,87 | 68,79 | 60,43 | 70,49 | 77,60 | 425,57 |
| ResearchRubrics | 73,23 | 68,13 | 59,06 | 67,86 | 72,51 | 395,04 |
| τ³ | 68,91 | 62,35 | 64,16 | 70,60 | 76,30 | 54,62 |
| OAB | 89,20 | 87,36 | 94,95 | 92,07 | 86,12 | 41,26 |
| Magis | 62,81 | 57,97 | 71,23 | 67,54 | 63,04 | 49,90 |
| Prosa-PT | 90,58 | 84,43 | 78,17 | 84,02 | 87,09 | 20,77 |
| BLUEX v2 | 93,31 | 93,19 | 88,95 | 95,14 | 95,65 | 14,17 |
| MARCA público | 95,04 | 95,05 | 93,31 | 95,46 | 90,13 | 126,61 |
| BRoverbs | 91,02 | 96,55 | 98,53 | 97,58 | 97,84 | 0,87 |
| CondutaBench | 89,73 | 86,03 | 82,98 | 90,59 | 88,85 | 23,42 |
| ENEM-VL | 96,18 | 96,58 | 96,43 | 95,57 | 96,13 | 1,59 |
| ENADE-QA | 87,71 | 87,99 | 90,36 | 86,59 | 89,11 | 5,12 |

O símbolo — indica ausência de resultado comparável. † indica uma referência externa. ≈ identifica uma aproximação. A coluna de custo é do S5.1. O [JSON completo](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/results.json) também traz os custos disponíveis dos outros quatro modelos.

Os resultados de programação vêm de avaliações anteriores. Esta versão exclui as parciais de novas execuções. O DeepSWE usa 113 tarefas. O SWE-bench Verified usa 500 e o Terminal-Bench 2.1 usa 89. No DeepSWE, a execução antiga do S5 terminou com 4 acertos, repetições e problemas na entrega das alterações. Por isso, ficou fora da comparação principal.

## Conferir a tabela sem chamar APIs

Use Python 3.13 e um clone do repositório. O verificador usa apenas a biblioteca padrão.

~~~bash
git clone https://github.com/maritaca-ai/observatorio-maritaca.git
cd observatorio-maritaca
test -d comparisons/s5.1 || git switch --detach origin/s51-reproduction-20261224
cd comparisons/s5.1
python3.13 verify.py
python3.13 verify.py --cache 0
~~~

O primeiro comando de verificação confere a integridade dos arquivos, as 15 notas do S5.1, outras 10 notas com componentes disponíveis, 65 custos e cinco referências externas sem preço. Para as quatro notas históricas do SWE-bench e do Terminal-Bench, a verificação apenas confere a compatibilidade com a contagem inferida da nota arredondada. O segundo comando simula o custo do S5.1 sem cache.

Os arquivos em [audit](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/audit) permitem refazer cálculos sem acesso às respostas ou às credenciais. Cada linha usa o SHA-256 do identificador público da tarefa em UTF-8. Em DRACO e ResearchRubrics, os pesos e votos binários seguem a ordem dos critérios do conjunto de dados. Um voto 1 indica critério satisfeito. Em DeepSWE, cada linha contém o resultado e o consumo da tentativa selecionada. Os demais componentes estão em `score_basis` no JSON. As listas de notas em `score_basis.values` estão em ordem crescente e não associam perguntas entre modelos.

## Rodar DRACO e ResearchRubrics pela API

O [executor](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/research/run.py) inclui prompts, ferramentas, controle de janela, política de tentativas, juiz e cálculo das notas. Use Linux ou macOS, CPython 3.13.2 e o [ambiente fixado](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/research/requirements.lock). A preparação baixa dados públicos e verifica os hashes de [DRACO](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/research/draco/dataset_manifest.json) e [ResearchRubrics](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/research/rr/upstream_manifest.json).

~~~bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r research/requirements.lock
python -m unittest -v test_reproduction
python research/run.py draco prepare
python research/run.py researchrubrics prepare
~~~

**A geração, as buscas e o julgamento podem gerar cobranças.** Forneça `MARITACA_API_KEY` e `SERPER_API_KEY` pelo ambiente. Para candidatos externos, forneça também `OPENROUTER_API_KEY`. Mantenha os arquivos de execução locais. Eles contêm prompts, respostas e registros das ferramentas.

~~~bash
set -e
for bench in draco researchrubrics
do
  python research/run.py "$bench" generate --model s51 --workers 12
  python research/run.py "$bench" judge --model s51 --judge-workers 16
  python research/run.py "$bench" score --model s51
done
~~~

Use o mesmo identificador nas três fases. As opções são `s51`, `s5`, `luna`, `haiku` e `ds1214`. A fase `score` lê os arquivos da própria execução. Os resultados ficam em `runs/<benchmark>/<modelo>/`. Repita uma fase interrompida com os mesmos argumentos para aproveitar os registros válidos. Escolha outro `--output` para começar uma execução independente. O paralelismo é configurável. A amostragem, as páginas consultadas e os modelos servidos pelos provedores podem mudar entre execuções.

- **Geração.** S5.1 xhigh pela API Maritaca, penalidade de presença 1,5, sem limite por bloco de raciocínio e com limite total de 65.536 tokens de saída por chamada. S5 usa 65.536, Luna e Haiku 128.000, DeepSeek 131.072. O protocolo reserva uma janela de 1.000.000 e usa um orçamento de entrada comum de 864.832 tokens. Próximo do limite, usa o consumo informado pelo provedor e um limite conservador em bytes para novas mensagens. Recorta primeiro os resultados antigos de ferramentas.
- **Busca.** Serper com localização Brasil, até 100 chamadas de ferramenta e trechos de 10.000 caracteres. O candidato recebe a pergunta sem as rubricas.
- **Tentativas.** Uma resposta truncada, bloqueada ou vazia permite repetir a trajetória, até três tentativas. Vale a primeira válida. Três falhas desse tipo resultam em zero. Falhas de transporte deixam trabalho pendente. Em uma chamada do S5.1 no ResearchRubrics, uma resposta vazia foi recuperada repetindo o mesmo turno. O leitor aceita esse registro quando a requisição coincide. No Haiku, a terceira tentativa usou xhigh nos [cinco casos identificados](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/research/haiku-third-attempt.json), três em DRACO e dois em ResearchRubrics.
- **Julgamento.** S5 xhigh avalia um critério por vez. Cada pergunta recebe 100 vezes a soma dos pesos atendidos dividida pela soma dos pesos positivos. DRACO limita o resultado ao intervalo de 0 a 100 e tira a média de 100 perguntas com 3.934 critérios. ResearchRubrics preserva valores negativos e tira a média de 101 perguntas com 2.593 critérios.

## Recuperar o ambiente e os avaliadores em português

O comando abaixo extrai do clone as nove pastas `fork/`, seus protocolos, os arquivos de dependências e o código compartilhado. Usa a [revisão do Observatório](https://github.com/maritaca-ai/observatorio-maritaca/tree/59f5f6a97ae761266baab21d7defd1aaca34b347) e inclui o [módulo de critérios do BLUEX v2](https://github.com/maritaca-ai/observatorio-maritaca/blob/b01190520c6c90f8d3cc64c59ebfc5e51e2cb523/src/s5_nano/bluex_criteria.py). Um clone raso pode precisar de `git fetch --unshallow`. O diretório de destino precisa ser novo.

~~~bash
python3.13 prepare_harness.py
cd .cache/observatory
bash scripts/setup.sh
bash scripts/setup_remaining.sh
cd ../..
~~~

Os instaladores usam `uv` e Python 3.12. As instruções de cada benchmark e as revisões das fontes ficam em `benchmarks/<área>/<benchmark>/`. O arquivo gerado `s51-profiles.json` contém os parâmetros de requisição para um servidor compatível com o checkpoint. Os scripts originais têm perfis de outros modelos. Para avaliar um endpoint próprio, use os prompts e parsers dos respectivos `fork/` com o perfil gerado. A preparação não inicia inferência nem fornece pesos ou acesso a um servidor. O BLUEX requer a [associação por ID](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/../s5/bluex-v2/README.md) na etapa de julgamento.

O S5.1 foi avaliado em BF16, esforço xhigh, com raciocínio preservado, penalidade de presença 1,5, top-p 0,95, top-k 20 e até 65.536 tokens de saída por chamada. A temperatura foi 1,0, exceto em OAB e MAGIS, com 0,7. A janela foi de 1 milhão em OAB, MAGIS e MARCA e de 262.144 nos demais benchmarks de português. O campo `input_sha256` identifica a entrada preparada da campanha. O campo `git_tree` fixa a versão de cada avaliador.

| Benchmark | População e cálculo |
| --- | --- |
| OAB | 210 questões em 42 provas. Média dos pontos por prova × 10. Juiz GPT-5.2 high. |
| MAGIS | 74 questões em 24 seções. Média dos pontos por seção × 10. Juiz Claude Opus 4.6 high. |
| MARCA público | 52 itens em português e 52 em inglês, uma trajetória por item e até 40 iterações. Média dos dois idiomas. Juiz GPT-4.1. |
| Prosa-PT | 1.000 gerações e 981 conversas elegíveis. O S5.1 atendeu 7.612 de 8.404 rubricas com decisão válida. Quatro de 8.408 ficaram sem decisão. Juiz GPT-4.1. |
| BLUEX v2 | 173 questões textuais e 395 subitens sequenciais. Média dos subitens × 10. Juiz Sabiá-4. |
| BRoverbs | 579 itens por direção. Média das duas acurácias, um exemplo por item e semente 42. |
| CondutaBench | Amostra fixa de 140 questões em 14 diretrizes. Média ponderada pelo tamanho dos grupos, com as penalidades nativas. Juiz Sabiá-4-Thinking. |
| ENEM-VL | Acurácia em 1.988 questões textuais de 2020 a 2025, sem questões anuladas ou com imagens. |
| ENADE-QA | Acurácia em 716 questões de ciências da saúde com o prompt S1. |

## Outros ambientes e limites de reprodução

- **τ³.** [Sierra v1.0.1](https://github.com/sierra-research/tau2-bench/tree/fc0055dc4e0a316c3f83133267fbd6faaa770992), uma trajetória por tarefa, 200 passos, semente 300 e usuário GPT-4.1 de 14/04/2025. Média simples dos quatro domínios. Airline tem 50 tarefas, retail e telecom têm 114 cada e banking_knowledge tem 97. A configuração de simulação está em [protocols.json](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/protocols.json).
- **DeepSWE v1.1.** [Dados](https://github.com/datacurve-ai/deep-swe/tree/0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea) e [Pier](https://github.com/datacurve-ai/pier/tree/0c802fc067a425345b24d1c69411aa98acf61a1d) com mini-swe-agent 2.4.6, janela de 1 milhão de tokens, 500 passos e compactação preventiva desligada. Repetimos quatro tarefas interrompidas por tempo, com paralelismo 12. As novas execuções substituem as quatro originais na nota e no custo. O [registro por tarefa](https://github.com/maritaca-ai/observatorio-maritaca/tree/711e413722a2f096b6facd8157f432f6567c7f1b/comparisons/s5.1/audit/deepswe.jsonl) permite conferir 70 acertos em 113 tarefas. O pacote registra o hash da adaptação de execução do Pier. A adaptação específica do servidor e os pesos do checkpoint ficam fora desta distribuição.
- **SWE-bench Verified e Terminal-Bench 2.1.** Os resumos históricos permitem conferir notas arredondadas e custos aproximados. Os registros completos de execução não estão disponíveis neste pacote.
- **Referências externas.** Os resultados de Luna e Haiku em programação vêm da [Microsoft AI](https://microsoft.ai/news/introducing-mai-code-2-and-mai-code-2-flash/). A referência do DeepSeek no DeepSWE foi estimada a partir do [gráfico do desenvolvedor](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/resolve/main/assets/dsv41_pareto.png). Os ambientes e agentes podem diferir entre fontes.

## Como calculamos os custos

`usage` guarda pares de tokens de entrada e saída por faixa tarifária. A saída inclui o raciocínio contabilizado pelo provedor. `pricing_per_million` traz, nessa ordem, os preços de entrada sem cache, entrada em cache e saída por milhão. Os limiares de contexto longo são aplicados por chamada antes de somar os tokens.

Com 90% de cache, o preço efetivo da entrada é 0,1 × preço normal + 0,9 × preço em cache. O custo por mil é a soma dos produtos de tokens pelos preços por milhão, dividida por 1.000 e pelo número de tarefas, com conversão para reais quando aplicável. Usamos PTAX de venda de 30/11/2026, R$ 5,5501 por dólar. S5 e S5.1 seguem a mesma tarifa de R$ 0,50, R$ 0,05 e R$ 2,50 por milhão.

O cálculo de 24 de dezembro em `results.json` cobre a geração do candidato. Juízes, usuário simulado, busca, leitura e infraestrutura ficam fora. A fração de cache é uma hipótese comum para comparação. O valor cobrado pelo provedor pode diferir. No DeepSeek, 11 chamadas sem consumo registrado foram estimadas pela média das chamadas medidas do respectivo benchmark. Os campos `measured_calls`, `imputed_calls` e `estimated` permitem identificar o ajuste. Células `s5_reference` reutilizam notas da campanha anterior com o custo recalculado. Células `external` não recebem custo imputado.
