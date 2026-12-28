# S5.1 · 16 benchmarks

Resultados de 28 de dezembro de 2026 com esforço de raciocínio `xhigh`. A média simples foi **82,31 pontos**, com custo médio de **R$ 249,65 por mil tarefas**. Os números abaixo usam a população completa definida para cada benchmark.

[Metodologia](METODOLOGIA.md) · [Protocolos e revisões](protocols.json) · [Resultados sem arredondamento](results.json) · [Arquivos e hashes](manifest.json) · [Edição anterior de 15 benchmarks](historical/2026-12-24/)

## Conferir a tabela sem chamadas de API

Em um clone completo do Observatório, execute os comandos abaixo a partir da raiz. O verificador usa apenas a biblioteca padrão do Python 3.13. Ele confere os hashes, recalcula notas e custos a partir das [evidências](evidence/) e exige que os 16 pares coincidam com a referência antes do arredondamento.

```bash
cd comparisons/s5.1
python3.13 verify.py
```

| Benchmark | Nota | R$ por mil tarefas |
|---|---:|---:|
| DRACO | 76,78 | 1.078,13 |
| ResearchRubrics | 73,91 | 714,42 |
| DeepSWE v1.1 | 62,83 | 1.100,66 |
| SWE-bench Verified | 79,40 | 188,27 |
| [Terminal-Bench 2.1 (77/89)](METODOLOGIA.md#terminal-bench-21) | 76,62 | 256,73 |
| APEX-Agents v1.1 | 76,09 | 239,61 |
| Tau 3 | 68,91 | 54,62 |
| OAB | 89,20 | 41,26 |
| Magis-Bench | 62,81 | 49,90 |
| Prosa-PT | 90,58 | 20,77 |
| BLUEX v2 | 93,31 | 14,17 |
| MARCA | 95,04 | 204,94 |
| BRoverbs | 97,93 | 0,87 |
| CondutaBench | 89,73 | 23,42 |
| ENEM-VL | 96,18 | 1,59 |
| ENADE-QA | 87,71 | 5,12 |

O APEX preserva o valor da prévia. O cálculo direto em reais dá R$ 244,01 por mil tarefas. A [metodologia](METODOLOGIA.md#custos) explica a diferença.

## Rodar os modelos de novo

| Conjunto | Código e instruções | Registros usados na conferência |
|---|---|---|
| DRACO e ResearchRubrics | [Pesquisa](research/README.md) | [Pesos e votos de cada rodada](evidence/research.json) |
| DeepSWE, SWE-bench Verified e Terminal-Bench 2.1 | [Programação](coding/README.md) | [Seleção, tentativas, decisões e tokens](evidence/coding.json) |
| APEX-Agents v1.1 | [APEX](apex/README.md) | [954 decisões de critérios](evidence/apex.json) |
| τ³ e os nove benchmarks PT-BR | [Checkpoint e avaliadores](checkpoint/README.md) | [Componentes das notas e tokens](evidence/checkpoint.json) |

Os comandos partem de `comparisons/s5.1`. Cada guia distingue preparação, inferência e pontuação. As execuções completas exigem acesso aos dados, aos modelos e aos serviços indicados. Podem gerar cobranças. As etapas de PT-BR e τ³ usaram um checkpoint BF16 com configuração própria de inferência. Os pesos não fazem parte do repositório. A disponibilidade de juízes históricos, as respostas de ferramentas externas e a amostragem podem mudar os resultados de uma nova execução.

Os adaptadores públicos substituem o agendador, o armazenamento de credenciais e a infraestrutura privada da campanha. As evidências permitem conferir a agregação sem distribuir históricos de conversas, raciocínio privado ou entregas de agentes. Para PT-BR e τ³ há componentes agregados, sem uma cópia de cada julgamento individual.

## Testes locais

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r research/requirements.lock -r bridge-requirements.txt
python -m unittest -v test_reproduction test_bridge
python apex/test_audit.py
```

Use ambientes separados para o checkpoint, Harbor e Pier. Guarde as chaves no ambiente do processo que faz a chamada. Os diretórios `.cache/` e `runs/` ficam fora do Git. Use um diretório limpo para uma nova campanha. Não execute com `python -O`, pois os adaptadores validam entradas com asserções.
