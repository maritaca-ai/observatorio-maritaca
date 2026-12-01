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

Fonte imutável: `zanez/evaluations/public-competitors-cost-score-20261201:v3`.
SHA-256 de `results.json`: `6fdcb5b029b2672b63cce9028b9f4e86dcc5239adbdf82a9d5d7e4488940fa53`.
Cada célula contém o link da execução correspondente. Os artefatos dessas
execuções preservam as respostas, os julgamentos e os recibos necessários para
reproduzir os agregados; não foram substituídos por valores arredondados.

## Protocolo

Dados, prompts, ferramentas, juízes, parsers e agregadores seguem o
[Observatório fixado](https://github.com/maritaca-ai/observatorio-maritaca/tree/59f5f6a97ae761266baab21d7defd1aaca34b347).
Os perfis de API usam os esforços solicitados, xhigh/max, em vez do sampler de
modelos abertos. τ³ segue o [Sierra v1.0.1 fixado](https://github.com/sierra-research/tau2-bench/tree/fc0055dc4e0a316c3f83133267fbd6faaa770992),
com 375 tarefas, uma trajetória por tarefa e média dos quatro domínios.
RR de S5 reutiliza 101 resultados de 08/11/2026. No DS, 100 resultados dessa
rodada foram preservados e um caso foi reavaliado em 01/12/2026. Populações e protocolos por benchmark estão no JSON e na página.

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
continuam valendo. No Haiku, dois casos do Prosa-PT esgotaram 256 mil tokens
nas três tentativas e três casos sofreram bloqueio de conteúdo (Prosa-PT,
DRACO e ENEM). Esses casos continuam valendo zero, sem asterisco na tabela.
As demais falhas e suas causas permanecem nos resultados e recibos por célula.

Custos: reais por mil perguntas/tarefas nativas, incluindo todos os turnos,
subitens, raciocínio e tentativas, sem descontos de cache, horário ou Batch.
Juízes, busca, leitura e simulador são excluídos. Câmbio PTAX venda de 30/11/2026:
R$ 5,5501/US$. Tarifas e contagens medidas estão no JSON.

Foram reavaliados os 105 casos afetados por 116 tentativas sem uso registrado,
incluindo a perda de recibos no τ³ por disco cheio. As trajetórias completas
foram substituídas; casos não afetados foram preservados. Uma reserva de 3 GiB
foi verificada antes das chamadas. Restam 6 novas tentativas sem uso
informado pela API; elas recebem a média das chamadas medidas do mesmo modelo
e benchmark e são identificadas por †. A estimativa não afirma cobrança pelo
provedor. As tentativas antigas substituídas e seu gasto histórico permanecem
nos artefatos de auditoria, separados do custo desta tabela.

A tabela mostra uma casa decimal; somente o menor custo é verde e negrito.
Scores não recebem destaque por posição. Não há média geral entre campanhas.

## Conferência offline

`python -m unittest discover -s observatory/tests -p 'test_s5.py'` confere a
identidade da fonte, os quatro registros por modelo e a normalização dos
custos. `observatory/build.py` executa a mesma validação na publicação.
