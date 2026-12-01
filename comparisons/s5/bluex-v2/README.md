# BLUEX v2: correção da associação de critérios

A revisão `criterion-ids-v2` corrige a associação entre a rubrica e as decisões
do Sabiá-4. O agregador anterior exigia que o campo `criterion` repetisse
literalmente o texto original. Aspas diferentes, pontuação, numeração removida
ou rótulos abreviados faziam decisões positivas desaparecerem do score.

| Modelo | Score anterior | Score corrigido | Decisões positivas recuperadas |
| --- | ---: | ---: | ---: |
| S5 xhigh | 91,0 | 93,2 | 17 |
| Luna 6 max | 85,2 | 89,0 | 34 |
| Haiku 5.5 max | 92,0 | 95,1 | 26 |
| DS V4.1 Flash 1017 max | 91,9 | 94,5 | 23 |

O recálculo preserva as 173 questões textuais, os 395 subitens por modelo,
as respostas dos candidatos, as rubricas, os veredictos reaproveitáveis e a
média das notas de 0–10 multiplicada por 10. Os custos de geração não mudam.
O total de 34 decisões recuperadas no Luna eleva o score a 88,784810; o
julgamento estruturalmente incompleto descrito abaixo leva a 88,953586.

## Associação dos julgamentos existentes

[reviewed-aliases.json](reviewed-aliases.json) registra explicitamente, por
subitem, os rótulos abreviados ou reformulados cuja correspondência foi
conferida contra a rubrica original. Os aliases são comuns aos quatro modelos.
As decisões `is_met` e suas justificativas não são alteradas. Não há matching
por similaridade nem associação pela posição do resultado na lista.

Em `usp_2023_d2_matematica_q06_b`, cada julgamento antigo devolveu dois
critérios diferentes para uma rubrica de três. Não havia correspondência
segura. Somente esse subitem foi julgado novamente, uma vez por modelo, com o
mesmo Sabiá-4, pergunta, gabarito, rubrica e resposta do candidato. A instrução
semântica original foi preservada; o pedido passou a exigir IDs e cobertura
completa. Todos os quatro julgamentos novos foram válidos na primeira chamada.

## Novas avaliações

O avaliador exige IDs `c001`, `c002`, etc., atribuídos aos critérios originais.
Valida cobertura completa, unicidade, IDs conhecidos e booleanos estritos.
Textos ou ordem de saída podem variar sem perder uma decisão. Julgamentos
malformados são repetidos até três chamadas totais; esgotadas as tentativas,
o erro é registrado e o subitem recebe zero conforme o protocolo existente.
O limite de erros do juiz permanece 10%. O cache de julgamentos tem um novo
namespace; as respostas dos candidatos continuam reutilizáveis.

A correção está em [bluex_criteria.py](../../../src/s5_nano/bluex_criteria.py)
e é usada tanto pelo fork nativo quanto pelo worker de provas. Não se alteram
retroativamente as campanhas históricas do S5 Nano: esta revisão publica os
quatro modelos da comparação S5 e corrige o avaliador para novas execuções.

## Reprodução offline

Na raiz deste repositório:

```sh
python comparisons/s5/bluex-v2/replay.py
PYTHONPATH=src python -m unittest discover -s tests -p 'test_bluex_*.py'
```

O replay não chama APIs nem requer credenciais. Os quatro arquivos JSONL
contêm a rubrica, a resposta final, o julgamento original, o julgamento
substituto quando necessário, os scores anterior/novo e hashes dos recibos.
O script refaz a associação e o cálculo de todos os 1.580 subitens, confere
os hashes de [summary.json](summary.json) e compara as quatro médias com
[results.json](../results.json). Os testes cobrem reordenação, rótulos
alterados, critérios semelhantes, duplicação, omissão e tentativas inválidas.
