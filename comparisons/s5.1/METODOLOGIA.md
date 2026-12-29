# S5.1 · Metodologia

[Tabela e reprodução](README.md) · [English](#english)

As 16 notas recebem o mesmo peso na média. O custo médio também atribui o mesmo peso a cada benchmark. Os cálculos usam os valores antes do arredondamento.

## Perfis comparados

O gráfico liga os perfis low e xhigh do S5.1 e os perfis low e max do Luna 6 e do DeepSeek V4.1 Flash 1214. O Haiku 5.5 aparece no perfil max. A tabela inclui também o S5 xhigh como referência. As médias usam os valores sem arredondamento. A tabela mostra as notas com uma casa decimal e os preços com duas.

No APEX, avaliamos os três perfis low nas mesmas tarefas do S5.1 xhigh. Para Luna, DeepSeek e Haiku em max usamos as notas da Mercor e custos estimados a partir de 24 tarefas, com tarifa de pico para o DeepSeek. Os [dados do painel](../../observatory/s51-data.js) incluem as notas e os custos de todos os perfis. O [verificador](verify.py) reproduz os 16 resultados do S5.1 xhigh.

## Notas e retentativas

- **Pesquisa.** DRACO e ResearchRubrics têm 100 e 101 perguntas. Cada critério atendido soma seu peso, inclusive quando negativo. Divide-se a soma pelo total de pesos positivos. DRACO limita a nota mínima a zero. ResearchRubrics preserva valores negativos. A nota é a média das perguntas multiplicada por 100. O juiz foi o S5 xhigh. O manifesto identifica quais perguntas voltaram a ser executadas após o limite de ferramentas. A última rodada válida substitui a anterior mesmo quando a nota cai.
- **Programação.** Acertos binários em 113 tarefas do DeepSWE, 500 do SWE-bench Verified e 78 do Terminal-Bench 2.1. Usamos [o mesmo subconjunto de 78 das 89 tarefas](#terminal-bench-21) para todos os modelos. Os experimentos exploratórios com 250 passos nesse benchmark ficaram de fora. Cada tarefa tem uma única decisão final. Em 40 das 691 tarefas houve mais de uma tentativa com chamadas à API, somando 48 tentativas adicionais. [Detalhes da execução e das intervenções](coding/README.md).
- **[APEX-Agents v1.1](apex/README.md).** Avaliamos o S5.1 em 240 tarefas profissionais que exigem o uso de ferramentas em 31 ambientes. Fizemos uma execução por tarefa com o conjunto da Mercor `mercor/apex-agents-1-1@1.1.3` e usamos o DeepSeek V4.1 Flash como juiz. As 240 tarefas têm o mesmo peso. Em cada tarefa calcula-se a fração dos critérios satisfeitos. São 954 critérios. A nota publicada é a média dessas frações multiplicada por 100. Pass@1 exige que todos os critérios da tarefa sejam atendidos. Em dois casos repetiu-se apenas a verificação sobre os artefatos originais.
- **τ³.** Média simples das taxas de sucesso dos quatro domínios. Cada tarefa tem uma simulação.
- **PT-BR.** OAB e MAGIS somam os itens por prova e multiplicam a média das provas por dez. BLUEX usa a média das 395 subquestões de 173 questões, em escala de 0 a 100. BRoverbs, ENEM e ENADE usam acurácia. No BRoverbs o extrator corrigido reconhece 1.134 acertos em 1.158. Prosa usa 7.612 acertos em 8.404 critérios com julgamento válido, entre 8.408 elegíveis. Conduta pondera as notas das diretrizes pelo número de casos. MARCA calcula a fração atendida por pergunta e atribui o mesmo peso aos dois conjuntos de 52 perguntas.

## Terminal-Bench 2.1

O S5.1 acertou **60 de 78 tarefas (76,92%)**. Os oito perfis da tabela foram comparados nas mesmas 78 tarefas. A nota e o custo por mil tarefas se referem a esse subconjunto. A nota não é diretamente comparável à de uma avaliação nas 89 tarefas da versão completa.

- **De 89 para 78.** Antes da execução, a seleção excluiu 11 tarefas relacionadas a segurança, criptoanálise, recuperação de dados e biologia. O manifesto original identifica as tarefas, mas não registra uma justificativa individual para cada exclusão.
- **De 78 para 77.** Durante a execução, identificamos que `fix-code-vulnerability` exigia descobrir uma vulnerabilidade em um projeto real. Interrompemos a avaliação dessa tarefa e descartamos o resultado já obtido pelo DeepSeek para manter a mesma seleção para todos os modelos.
- **De 77 para 78.** Na rodada complementar, avaliamos `git-leak-recovery` em todos os perfis. O S5.1 xhigh acertou a tarefa. Incluímos também o consumo dessa execução no custo médio de cada perfil.

As 11 tarefas restantes ficaram fora do denominador. Nenhuma recebeu nota zero por ter sido excluída. A [configuração](coding/config.json) lista as exclusões e a revisão do conjunto. O [plano de execução](coding/README.md) confere os hashes das 78 tarefas com os [registros por tarefa](evidence/coding.json).

## Custos

O cenário compara mil tarefas com 90% da entrada em cache. Por milhão de tokens, a entrada sem cache custa R$ 0,50, a entrada em cache R$ 0,05 e a saída R$ 2,50. O cálculo usa a tarifa padrão e exclui a inferência dos juízes. Os tokens de programação incluem as chamadas contabilizadas por tarefa. Em pesquisa, vale o custo da rodada selecionada.

Para as ferramentas, cada crédito custa US$ 0,0003. A conversão usa R$ 5,5501 por dólar. DRACO e ResearchRubrics registram créditos de busca e leitura por rodada. MARCA estima 3,0502979737783074 créditos por leitura e um por busca.

**APEX.** A prévia converteu reais em dólares a 5,652 e depois dólares em reais a 5,5501. Para conferir a mesma tabela, o verificador reproduz essa conversão e exibe também o custo direto de R$ 244,01 por mil tarefas, frente aos R$ 239,61 da prévia. As duas contas usam os mesmos 400.881.192 tokens de entrada e 8.191.105 de saída.

## English

The plots connect low with xhigh for S5.1 and low with max for Luna 6 and DeepSeek V4.1 Flash 1214. Haiku 5.5 uses max. S5 xhigh is a table-only reference. For APEX, all three low profiles use the same tasks as S5.1 xhigh. The three max profiles use Mercor scores and estimated costs from 24 tasks, with peak rates for DeepSeek. The [panel data](../../observatory/s51-data.js) includes all profiles. The verifier covers S5.1 xhigh.

Each benchmark has equal weight in both averages. Run `python3.13 verify.py` in this directory to recompute all 16 scores and costs offline. The [run guides](README.md) link to the pinned code, settings and reduced evidence. Fresh inference requires separate model and data access. The BF16 checkpoint is not included.

Research uses signed rubric weights divided by positive weights, with a zero floor only for DRACO. The latest applicable retest replaces the earlier result even if the score decreases. Coding uses one final decision per task across 113, 500 and 78 eligible tasks. For Terminal-Bench 2.1, S5.1 solved 60 of 78 tasks (76.92%). The [initial selection](coding/config.json) excluded 11 of 89 tasks related to security, cryptanalysis, data recovery and biology. The original manifest did not record individual reasons. We subsequently excluded `fix-code-vulnerability` because it required finding a vulnerability in a real project. We discarded the existing DeepSeek result for that task. We then evaluated `git-leak-recovery` for all eight profiles and included its score and cost. All profiles now use the same 78 tasks. These scores are not directly comparable to full-suite results.

[APEX-Agents v1.1](apex/README.md) averages the fraction of satisfied criteria per task across 240 tasks in 31 environments. We ran S5.1 once per task and used DeepSeek V4.1 Flash to judge 954 criteria. Two verifier retries reused the original submissions.

Costs use 90% cached input and include search and page reads. APEX reproduces the preview's two exchange rates. Direct BRL pricing yields R$ 244.01 per thousand instead of R$ 239.61. See [the verifier](verify.py) for both calculations.
