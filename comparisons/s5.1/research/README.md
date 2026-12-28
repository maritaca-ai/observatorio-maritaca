# DRACO e ResearchRubrics

Use o ambiente de [testes locais](../README.md#testes-locais). Todos os comandos partem de `comparisons/s5.1`. A preparação baixa os conjuntos públicos e verifica seus hashes. A geração usa `MARITACA_API_KEY` e `SERPER_API_KEY`. O julgamento usa `MARITACA_API_KEY` e exige acesso ao S5.

```bash
set -e
for b in draco researchrubrics
do
  for stage in initial retest informed
  do
    python research/run.py "$b" prepare --stage "$stage"
  done
done
```

A rodada inicial tem limite de 100 chamadas de ferramenta. A segunda permite 200 chamadas, até cinco por turno. A terceira informa o orçamento ao modelo no prompt e na última resposta de ferramenta do turno. Cada rodada usa um processo novo. Os conjuntos de reteste são os da campanha, selecionados pelo SHA-256 do identificador original em UTF-8.

| Rodada | DRACO | ResearchRubrics |
|---|---:|---:|
| initial | 100 | 101 |
| retest | 73 | 44 |
| informed | 17 | 5 |

Os comandos a seguir fazem chamadas pagas. A opção `--workers` controla o paralelismo de geração e `--judge-workers` o de julgamento. Os registros ficam em `runs/<rodada>/<benchmark>/s51`.

```bash
set -e
for b in draco researchrubrics
do
  for stage in initial retest informed
  do
    python research/run.py "$b" generate --stage "$stage" --workers 12
    python research/run.py "$b" judge --stage "$stage" --judge-workers 16
    python research/run.py "$b" score --stage "$stage"
  done
  python research/merge.py "$b"
done
```

A primeira resposta válida é aceita. Truncamento, bloqueio ou resposta vazia permitem até três tentativas. Três falhas de conteúdo resultam em zero. Erros de transporte sem evidência da falha de conteúdo interrompem o cálculo. O [agregador](merge.py) recusa grupos incompletos e substitui os resultados por ID na ordem acima.

Os [votos congelados](../evidence/research.json) seguem a ordem dos critérios de cada pergunta. Cada posição em `votes` vale zero ou um e corresponde ao peso na mesma posição de `weights`. Os campos de custo registram a parcela de tokens já em reais e os créditos das ferramentas.
