"""Verify and publish the separate S5 API comparison without changing Nano scores."""
import hashlib
import json
import math

SOURCE = 'comparisons/s5/'


def assert_public_metadata(value):
    if isinstance(value, dict):
        if {'artifact', 'baseline_artifact', 'wandb_url', 'wandb_artifact', 'run_id'} & value.keys():
            raise ValueError('Internal tracking metadata in public S5 results')
        for item in value.values():
            assert_public_metadata(item)
    elif isinstance(value, list):
        for item in value:
            assert_public_metadata(item)
    elif isinstance(value, str) and 'wandb.ai/' in value.lower():
        raise ValueError('Internal tracking metadata in public S5 results')


def export_s5(repo, output):
    raw = repo.bytes(SOURCE + 'results.json')
    manifest = repo.json(SOURCE + 'manifest.json')
    data = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != manifest['comparison_sha256']:
        raise ValueError('S5 results differ from the verified public snapshot')
    assert_public_metadata(data)
    assert_public_metadata(manifest)
    models, benchmarks = manifest['models'], manifest['benchmarks']
    if (data['status'] != 'complete' or not data['haiku_revision']['complete']
            or not data.get('usage_revision', {}).get('complete', True)
            or data['completed_cells'] != 48 or len(models) != 4 or len(benchmarks) != 12
            or set(data['models']) != set(models) or set(data['cells']) != set(benchmarks)):
        raise ValueError('Incomplete S5 comparison')
    groups = [b for ids in manifest['groups'].values() for b in ids]
    if sorted(groups) != sorted(benchmarks) or 's5-nano' in models:
        raise ValueError('S5 comparison population mismatch')
    records = {}
    for model in models:
        record = repo.json(SOURCE + 'models/' + model + '.json')
        assert_public_metadata(record)
        expected = {b: {'benchmark': data['benchmarks'][b], **data['cells'][b][model]} for b in benchmarks}
        if (record['model_id'] != model or record['name'] != data['models'][model]
                or record['source_sha256'] != digest or record['benchmarks'] != expected):
            raise ValueError('S5 per-model results mismatch: ' + model)
        records[model] = record
    for benchmark, cells in data['cells'].items():
        if set(cells) != set(models):
            raise ValueError('Missing S5 model: ' + benchmark)
        for cell in cells.values():
            cost = cell['cost']
            value = cost['standard_uncached_brl_per_1000']
            if not (math.isfinite(cell['score']) and math.isfinite(value) and value >= 0
                    and cell['status'] == 'complete' and 'url' not in cell):
                raise ValueError('Invalid S5 result: ' + benchmark)
            if cost['question_denominator'] != data['benchmarks'][benchmark]['n']:
                raise ValueError('S5 cost denominator mismatch: ' + benchmark)
            if not math.isclose(value, cost['standard_uncached_brl'] * 1000 / cost['question_denominator'], rel_tol=1e-10):
                raise ValueError('S5 cost normalization mismatch: ' + benchmark)
    (output / 's5-results.json').write_bytes(raw)
    # External JS supports the existing CSP; no inline script or model calls.
    (output / 's5-data.js').write_text('"use strict";\nconst S5Comparison = ' + json.dumps(data, ensure_ascii=True).replace('<', '\\u003c') + ';\n')
    (output / 's5').mkdir(exist_ok=True)
    for model, record in records.items():
        (output / 's5' / (model + '.json')).write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
    return {'models': len(models), 'benchmarks': len(benchmarks), 'cells': 48, 'sha256': digest}
