# BLUEX v2 · text

173 image-free questions; sequential subquestions; Sabiá-4 rubric judge.

O código utilizado está em `fork/`. As fontes e revisões estão em
[`upstream.lock.json`](upstream.lock.json); o protocolo está em
[`protocol.json`](protocol.json).

Execute `./run.sh --models s5-nano --modes thinking --endpoints CAMINHO`.
O adaptador comum grava `results/<modelo>/<benchmark>/<modo>/`, incluindo
respostas, parâmetros efetivos e julgamentos. `--plan` mostra os comandos sem executar.

Os resultados são conferidos por `python -m verifier`. Veja as diferenças
em [CHANGES.md](CHANGES.md).

## Criterion association revision

`criterion-ids-v2` associates judge decisions by stable rubric IDs instead of
verbatim criterion text. It validates complete one-to-one coverage and retries
malformed outputs within the existing three-attempt limit. The semantic judge
prompt, rubric, candidates, weights and population are unchanged. Both the
native fork and exams worker use `src/s5_nano/bluex_criteria.py`; the worker
versions the judgment cache and invalidates pre-revision completion markers.
See `comparisons/s5/bluex-v2/README.md` for the four-model replay and reviewed
legacy aliases. Run with the repository's `src` on `PYTHONPATH`.
