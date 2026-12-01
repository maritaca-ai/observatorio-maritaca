# S5 · resultados em benchmarks públicos

Esta campanha compara **S5 xhigh**, **Luna 6 max**, **Haiku 5.5 max** e
**DS V4.1 Flash 1017 max** em 12 benchmarks públicos, com 48 células finalizadas.
É separada da campanha do **S5 Nano** e não altera seu catálogo ou suas médias.

- [Tabela de scores e custos](https://observatorio.maritaca.ai/#s5)
- [Documentação do S5](https://docs.maritaca.ai/pt/s5)
- [Resultados completos](results.json) e [manifesto de publicação](manifest.json)
- [S5 xhigh](models/s5-xhigh.json), [Luna 6 max](models/luna6-max.json),
  [Haiku 5.5 max](models/haiku55-max.json), [DS V4.1 Flash 1017 max](models/ds41-max.json)

SHA-256 de `results.json`: `9a76c1890b9cc7672454c8378765a41d170d9974e141a6f0432b1b262d90ecd4`.
O arquivo público mantém os scores, as contagens de tokens, as tarifas e os
custos sem arredondamento. Os registros internos de execução são preservados
separadamente. Endereços e identificadores dos sistemas internos não fazem
parte desta exportação.

## Protocolo e reprodução

Dados, prompts, ferramentas, juízes, parsers e agregadores seguem o
[Observatório fixado](https://github.com/maritaca-ai/observatorio-maritaca/tree/59f5f6a97ae761266baab21d7defd1aaca34b347).
Para reproduzir, use os dados e avaliadores desse commit, com a correção de
associação de critérios do BLUEX v2 descrita abaixo. Preserve as populações
e os parâmetros abaixo e selecione os perfis de API xhigh/max indicados no
manifesto. As tarifas usadas estão em `pricing`, o câmbio em `fx_brl_per_usd`
e os denominadores em `benchmarks` e `cells` de `results.json`.

τ³ segue o [Sierra v1.0.1 fixado](https://github.com/sierra-research/tau2-bench/tree/fc0055dc4e0a316c3f83133267fbd6faaa770992),
com 375 tarefas, uma trajetória por tarefa e média dos quatro domínios.
RR de S5 reutiliza 101 resultados de 08/11/2026. No DS, 100 resultados dessa
rodada foram preservados e um caso foi reavaliado em 01/12/2026.

**Agentic English:** DRACO, RR e τ³. **PT-BR:** os demais benchmarks abaixo.

| Benchmark | Protocolo e população |
| --- | --- |
| OAB | 210 questões, 42 provas; todas as rodadas. GPT-5.2 high; média de pontos por prova × 10. |
| Magis | 74 questões, 24 seções; todas as rodadas. Claude Opus 4.6 high; média de pontos por seção × 10. |
| DRACO | 100 perguntas, 3.934 rubricas. Serper: 30 ferramentas, páginas de 10 mil caracteres. Juiz S5 none; pesos assinados, nota limitada a 0–100 por pergunta. |
| RR | 101 perguntas, 2.593 rubricas humanas originais. Serper: 30 ferramentas; controle de contexto nativo. Juiz S5 none; pesos assinados, sem truncar notas negativas. |
| Prosa-PT | 1.000 conversas geradas, 981 avaliadas, 8.408 rubricas elegíveis; 19 exclusões fixas. GPT-4.1 2025-04-14; proporção micro de rubricas selecionadas com veredicto válido. |
| BLUEX v2 | 173 questões textuais, 395 subitens sequenciais. Sabiá-4 via Responses; média das notas dos subitens × 10. |
| MARCA público | 52 PT + 52 EN. Agente público, k=1, até 40 iterações; busca/leitura e checklists dinâmicos congelados uma vez para todos. GPT-4.1 2025-04-14. |
| BRoverbs | 579 itens por direção; um exemplo diferente por item, seed 42. Prompt/parser públicos PoETa v2; média das duas acurácias. |
| CondutaBench | Amostra fixa de 140 de 715 questões, cobrindo as 14 diretrizes. Sabiá-4-Thinking, temperatura 0, limite 8.000; penalidades e média nativas. |
| ENEM-VL | Versão textual de 2020–2025: 1.988 questões; sem imagens ou anuladas. Cada ID é avaliado independentemente, inclusive prompts repetidos. |
| ENADE-QA | 716 questões de ciências da saúde; prompt S1 e parser nativos. Acurácia. |
| τ³-bench | 375 tarefas textuais: airline 50, retail 114, telecom 114, banking_knowledge 97. τ³ v1.0.1; protocolo nativo Sierra, ausente no catálogo do Observatório. Uma trajetória por tarefa (pass¹); média dos quatro domínios, com até três tentativas por chamada malsucedida. Usuário/juiz GPT-4.1 2025-04-14, seed 300, até 200 passos, banking alltools. O custo do GPT-4.1 que simula o usuário é excluído da tabela. |

## Revisões e tratamento de falhas

O BLUEX v2 usa a revisão `criterion-ids-v2`: associação explícita dos critérios,
394 julgamentos reaproveitados e um julgamento incompleto refeito por modelo.
[Correção, scores anteriores e reprodução offline](bluex-v2/README.md).


Os 12 scores do Haiku foram auditados; os 151 casos com truncagem em 128 mil
tokens foram reavaliados na API direta Anthropic com limite de 256 mil e esforço
max. Casos completos não afetados foram preservados. O custo da revisão exclui
as chamadas antigas substituídas e inclui todas as novas tentativas.

São feitas até três tentativas totais por chamada incompleta, mantendo modelo,
prompt e parâmetros. Casos sem resposta final recebem zero. Os limites nativos
de contexto e ferramentas continuam valendo. No Haiku, dois casos do Prosa-PT
esgotaram 256 mil tokens nas três tentativas e três casos sofreram bloqueio de
conteúdo (Prosa-PT, DRACO e ENEM). Esses casos continuam valendo zero.

Foram reavaliados os 105 casos afetados por 116 tentativas sem uso registrado,
incluindo a perda de recibos no τ³ por disco cheio. As trajetórias completas
foram substituídas; casos não afetados foram preservados. Uma reserva de 3 GiB
foi verificada antes das chamadas. Restam seis novas rejeições de contexto no
DS/MARCA sem uso informado pela API: dois casos, três tentativas cada.
Essas tentativas recebem a média das chamadas medidas do mesmo modelo e
benchmark. A estimativa não afirma cobrança pelo provedor. Os gastos históricos
substituídos permanecem separados do custo desta tabela.

## Custos comparáveis

Os custos incluem os tokens de entrada e saída do modelo avaliado, raciocínio,
todos os turnos, subitens e tentativas. Usam tarifas padrão, sem descontos de
cache, horário, Flex ou Batch, para que o resultado não dependa de reutilização
de prompts, momento de execução ou condições comerciais do provedor.

O cache depende de prefixos reutilizados e ainda disponíveis; repetir conteúdo
não garante acerto. Descontos por horário são uma regra separada. A
[documentação de cache](https://docs.maritaca.ai/pt/cache-de-prompt) explica essa
distinção e a interação com [Flex](https://docs.maritaca.ai/pt/flex-tier) e Batch.

São excluídos os modelos que dão notas e a busca e leitura de páginas.
A comparação mede custo de geração do modelo avaliado, não o custo total da
infraestrutura de avaliação.

O denominador é mil perguntas/tarefas nativas. A página em português usa BRL;
a página em inglês usa USD. A conversão utiliza o câmbio fixo PTAX venda de
30/11/2026: R$ 5,5501/US$. A tabela mostra uma casa decimal; somente o menor
custo é verde e negrito. Scores têm formatação uniforme, sem símbolos de nota.

## Conferência offline

`python -m unittest discover -s observatory/tests -p 'test_s5.py'` confere o
checksum da exportação, os quatro registros por modelo, a cobertura de 48
células, a normalização dos custos e a ausência de referências internas.
`observatory/build.py` executa a mesma validação na publicação.
