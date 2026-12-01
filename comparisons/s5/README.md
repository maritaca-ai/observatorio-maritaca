# S5 · benchmarks públicos

Esta campanha compara **S5 xhigh**, **Luna 6 max**, **Haiku 5.5 max** e
**DS V4.1 Flash 1017 max** em 12 benchmarks públicos, com 48 células finalizadas.
É separada da campanha do **S5 Nano** e não altera seu catálogo ou suas médias.

- [Tabela interativa: scores e custos](https://maritaca-ai.github.io/observatorio-maritaca/#s5)
- [Documentação do S5](https://docs.maritaca.ai/pt/s5)
- [Resultados completos](results.json) e [manifesto de publicação](manifest.json)
- [S5 xhigh](models/s5-xhigh.json), [Luna 6 max](models/luna6-max.json),
  [Haiku 5.5 max](models/haiku55-max.json), [DS V4.1 Flash 1017 max](models/ds41-max.json)
- [Resultados, respostas, julgamentos e recibos no W&B](https://wandb.ai/zanez/evaluations/runs/public-competitors-cost-score-20261201)

Fonte imutável: `zanez/evaluations/public-competitors-cost-score-20261201:v2`.
SHA-256 de `results.json`: `ef1e26a16e3e3e3d0d88a1322eaf26acd02ee7cdd96870af2bbb5ccfb8293fed`.
Cada célula contém o link da execução correspondente. Os artefatos dessas
execuções preservam as respostas, os julgamentos e os recibos necessários para
reproduzir os agregados; não foram substituídos por valores arredondados.

## Protocolo

Dados, prompts, ferramentas, juízes, parsers e agregadores seguem o
[Observatório fixado](https://github.com/maritaca-ai/observatorio-maritaca/tree/59f5f6a97ae761266baab21d7defd1aaca34b347).
Os perfis de API usam os esforços solicitados, xhigh/max, em vez do sampler de
modelos abertos. τ³ segue o [Sierra v1.0.1 fixado](https://github.com/sierra-research/tau2-bench/tree/fc0055dc4e0a316c3f83133267fbd6faaa770992),
com 375 tarefas, uma trajetória por tarefa e média dos quatro domínios.
RR de S5 e DS reutiliza resultados de 08/11/2026; as outras 46 combinações são
desta rodada. Populações e protocolos por benchmark estão no JSON e na página.

**Agentic English:** DRACO, RR e τ³. **PT-BR:** OAB, Magis, Prosa-PT, BLUEX v2,
MARCA público, BRoverbs, CondutaBench, ENEM-VL e ENADE-QA. MARCA inclui 52
perguntas PT e 52 EN; ENEM e BLUEX são textuais; Conduta usa 140 itens.

Os 12 scores do Haiku foram auditados; os 151 casos com truncagem em 128 mil
tokens foram reavaliados na API direta Anthropic com limite de 256 mil e esforço
max. Casos completos não afetados foram preservados. O custo da revisão exclui
as chamadas antigas substituídas e inclui todas as novas tentativas.

## Falhas e custos

Até três tentativas totais por chamada incompleta, mantendo os parâmetros.
Casos sem resposta final recebem zero. Limites nativos de contexto/ferramentas
continuam valendo. Os 11 casos sem resposta são: dois limites de 256 mil no
Prosa-PT/Haiku; três bloqueios de conteúdo do Haiku; quatro limites de contexto
no MARCA (dois Luna e dois DS); um orçamento nativo de contexto esgotado no
RR/Luna; uma saída final vazia no DRACO/S5, encerrada com `stop`.

Custos: reais por mil perguntas/tarefas nativas, incluindo todos os turnos,
subitens, raciocínio e tentativas, sem descontos de cache, horário ou Batch.
Juízes, busca, leitura e simulador são excluídos. Câmbio PTAX venda de 30/11/2026:
R$ 5,5501/US$. Tarifas e contagens medidas estão no JSON.

Uso ausente recebe o custo médio das chamadas medidas do mesmo modelo e
benchmark, identificado por †. No τ³ houve disco local cheio durante chamadas
em andamento, impedindo salvar alguns recibos. Também houve timeouts, rejeições
por contexto e um recibo histórico de RR sem uso. As chamadas foram retomadas;
a estimativa das tentativas sem uso não afirma cobrança pelo provedor.

A tabela mostra uma casa decimal; somente o menor custo é verde e negrito.
Scores não recebem destaque por posição. Não há média geral entre campanhas.

## Conferência offline

`python -m unittest discover -s observatory/tests -p 'test_s5.py'` confere a
identidade da fonte, os quatro registros por modelo e a normalização dos
custos. `observatory/build.py` executa a mesma validação na publicação.
