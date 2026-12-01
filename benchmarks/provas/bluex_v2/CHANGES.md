# Integração da saída

A implementação e os recortes usados na campanha são preservados. Os presets
explícitos de cada modelo prevalecem sobre defaults do benchmark. Somente a
resposta final recebe nota. O registro por turno conserva o reasoning separado.

A saída nativa fica no diretório de execução; `s5_nano.export_results` seleciona
os registros finais e grava o formato comum em `results/`. O exportador não
faz chamadas ao modelo nem ao juiz. A verificação aritmética ocorre antes de
promover uma pasta completa. As diferenças do protocolo estão em `protocol.json`.

## Criterion association revision

`criterion-ids-v2` associates judge decisions by stable rubric IDs instead of
verbatim criterion text. It validates complete one-to-one coverage and retries
malformed outputs within the existing three-attempt limit. The semantic judge
prompt, rubric, candidates, weights and population are unchanged. Both the
native fork and exams worker use `src/s5_nano/bluex_criteria.py`; the worker
versions the judgment cache and invalidates pre-revision completion markers.
See `comparisons/s5/bluex-v2/README.md` for the four-model replay and reviewed
legacy aliases. Run with the repository's `src` on `PYTHONPATH`.
