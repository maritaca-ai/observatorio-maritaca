# S5.1 · Metodologia

[Tabela e reprodução](README.md) · [English](#english)

As 16 notas recebem o mesmo peso na média. O custo médio também atribui o mesmo peso a cada benchmark. Os cálculos usam os valores antes do arredondamento.

## Notas e retentativas

- **Pesquisa.** DRACO e ResearchRubrics têm 100 e 101 perguntas. Cada critério atendido soma seu peso, inclusive quando negativo. Divide-se a soma pelo total de pesos positivos. DRACO limita a nota mínima a zero. ResearchRubrics preserva valores negativos. A nota é a média das perguntas multiplicada por 100. O juiz foi o S5 xhigh. O manifesto identifica quais perguntas voltaram a ser executadas após o limite de ferramentas. A última rodada válida substitui a anterior mesmo quando a nota cai.
- **Programação.** Acertos binários em 113 tarefas do DeepSWE, 500 do SWE-bench Verified e 77 do Terminal-Bench 2.1. O Terminal-Bench tem 89 tarefas na origem, 78 na seleção inicial e 77 na seleção publicada. Os experimentos exploratórios com 250 passos nesse benchmark ficaram de fora. Cada tarefa tem uma única decisão final. Em 40 das 690 tarefas houve mais de uma tentativa com chamadas à API, somando 48 tentativas adicionais. [Detalhes da execução e das intervenções](coding/README.md).
- **APEX.** As 240 tarefas têm o mesmo peso. Em cada tarefa calcula-se a fração dos critérios satisfeitos. São 954 critérios. A nota publicada é a média dessas frações multiplicada por 100. Pass@1 exige que todos os critérios da tarefa sejam atendidos. Em dois casos repetiu-se apenas a verificação sobre os artefatos originais.
- **τ³.** Média simples das taxas de sucesso dos quatro domínios. Cada tarefa tem uma simulação.
- **PT-BR.** OAB e MAGIS somam os itens por prova e multiplicam a média das provas por dez. BLUEX usa a média das 395 subquestões de 173 questões, em escala de 0 a 100. BRoverbs, ENEM e ENADE usam acurácia. No BRoverbs o extrator corrigido reconhece 1.134 acertos em 1.158. Prosa usa 7.612 acertos em 8.404 critérios com julgamento válido, entre 8.408 elegíveis. Conduta pondera as notas das diretrizes pelo número de casos. MARCA calcula a fração atendida por pergunta e atribui o mesmo peso aos dois conjuntos de 52 perguntas.

## Custos

O cenário compara mil tarefas com 90% da entrada em cache. Por milhão de tokens, a entrada sem cache custa R$ 0,50, a entrada em cache R$ 0,05 e a saída R$ 2,50. O cálculo usa a tarifa padrão e exclui a inferência dos juízes. Os tokens de programação incluem as chamadas contabilizadas por tarefa. Em pesquisa, vale o custo da rodada selecionada.

Para as ferramentas, cada crédito custa US$ 0,0003. A conversão usa R$ 5,5501 por dólar. DRACO e ResearchRubrics registram créditos de busca e leitura por rodada. MARCA estima 3,0502979737783074 créditos por leitura e um por busca.

**APEX.** A prévia converteu reais em dólares a 5,652 e depois dólares em reais a 5,5501. Para conferir a mesma tabela, o verificador reproduz essa conversão e exibe também o custo direto de R$ 244,01 por mil tarefas, frente aos R$ 239,61 da prévia. As duas contas usam os mesmos 400.881.192 tokens de entrada e 8.191.105 de saída.

## English

Each benchmark has equal weight in both averages. Run `python3.13 verify.py` in this directory to recompute all 16 scores and costs offline. The [run guides](README.md) link to the pinned code, settings and reduced evidence. Fresh inference requires separate model and data access. The BF16 checkpoint is not included.

Research uses signed rubric weights divided by positive weights, with a zero floor only for DRACO. The latest applicable retest replaces the earlier result even if the score decreases. Coding uses one final decision per task across 113, 500 and 77 eligible tasks. APEX averages the fraction of satisfied criteria per task across 240 tasks. Two verifier retries reused the original submissions.

Costs use 90% cached input and include search and page reads. APEX reproduces the preview's two exchange rates. Direct BRL pricing yields R$ 244.01 per thousand instead of R$ 239.61. See [the verifier](verify.py) for both calculations.
