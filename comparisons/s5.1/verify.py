"""Recompute the S5.1 comparison offline with Python's standard library."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent


def check(ok, message):
    if not ok:
        raise ValueError(message)


def recompute(basis):
    metric = basis['metric']
    if metric in ('accuracy', 'rounded_accuracy'):
        score = 100 * basis['correct'] / basis['n']
        return round(score, 1) if metric == 'rounded_accuracy' else score
    if metric == 'macro_accuracy':
        return 100 * mean(num / den for num, den in basis['groups'].values())
    if metric == 'weighted_mean':
        groups = basis['groups']
        return sum(x * n for x, n in groups) / sum(n for x, n in groups)
    if metric == 'macro':
        return mean(basis['values'])
    if metric == 'mean_times_ten':
        return 10 * mean(basis['values'])
    raise ValueError(metric)


def price(cell, profile, n, fx, hit):
    """Compute per-call tier totals, then scale to 1,000 native tasks."""
    total = 0
    for band, (prompt, output) in cell['usage'].items():
        check(prompt >= 0 and output >= 0, 'Negative usage')
        full, cached, completion = profile[band]
        total += prompt * ((1-hit)*full + hit*cached) + output * completion
    if cell.get('imputed_calls', 0):
        check(cell.get('estimated'), 'Missing imputation flag')
        total *= 1 + cell['imputed_calls'] / cell['measured_calls']
    return total * (fx if profile['currency'] == 'USD' else 1) / (1000 * n)


def task_audit(root, data):
    def read_rows(key):
        rows = [json.loads(line) for line in (root/'audit'/f'{key}.jsonl').read_text().splitlines()]
        check(len(rows) == len({r['id_sha256'] for r in rows}) == data['benchmarks'][key]['n'], key)
        return rows

    for key in ('draco', 'researchrubrics'):
        values, count = [], 0
        for row in read_rows(key):
            weights, votes = row['weights'], row['votes']
            check(len(weights) == len(votes) and all(v in (0, 1) for v in votes), key)
            denominator = sum(w for w in weights if w > 0)
            check(denominator > 0, key)
            raw = sum(w * v for w, v in zip(weights, votes))
            value = 100 * raw / denominator
            values.append(min(100, max(value, 0)) if key == 'draco' else value)
            count += len(votes)
        expected = data['cells'][key]['s51-xhigh']['score_basis']['values']
        check(count == data['benchmarks'][key]['criteria'], key)
        check(len(expected) == len(values) and all(math.isclose(x, y, abs_tol=1e-10)
              for x, y in zip(sorted(values), sorted(expected))), key + ' votes')

    tasks = read_rows('deepswe')
    cell = data['cells']['deepswe']['s51-xhigh']
    check(all(t['reward'] in (0, 1) for t in tasks), 'DeepSWE rewards')
    check(sum(t['reward'] for t in tasks) == cell['score_basis']['correct'], 'DeepSWE accuracy')
    check(sum(t['replacement'] for t in tasks) == cell['replaced_timeouts'] == 4, 'DeepSWE retries')
    usage = [sum(t[k] for t in tasks) for k in ('prompt_tokens', 'completion_tokens')]
    check(usage == cell['usage']['regular'], 'DeepSWE usage')


def verify(root=HERE, hit=0.90):
    check(0 <= hit <= 1, 'Cache share must be a fraction')
    def load(f):
        return json.loads((root/f).read_text(encoding='utf-8'))
    manifest = load('manifest.json')
    required = {'results.json', 'protocols.json', 'audit/deepswe.jsonl',
                'audit/draco.jsonl', 'audit/researchrubrics.jsonl'}
    check(required <= set(manifest['sha256']), 'Missing checksums')
    for name, digest in manifest['sha256'].items():
        check((root/name).resolve().is_relative_to(root.resolve()), 'Unsafe manifest path')
        check(hashlib.sha256((root/name).read_bytes()).hexdigest() == digest, name)
    data = load('results.json')
    task_audit(root, data)
    check(manifest['campaign'] == data['campaign'], 'Campaign')
    check(set(load('protocols.json')['benchmarks']) == set(data['cells']), 'Protocols')
    check(data['input_cache_share'] == .9 and data['fx_brl_per_usd'] == 5.5501, 'Pricing')
    check(set(data['cells']) == set(data['benchmarks']) == set(manifest['benchmarks']), 'Catalog')
    check(set(data['models']) == set(manifest['models']), 'Models')
    for key in data['models']:
        profile = load(f'models/{key}.json')
        check(profile['model_id'] == key and profile['source_sha256'] == manifest['sha256']['results.json'], key)
        check(profile['benchmarks'] == {b: v[key] for b, v in data['cells'].items() if key in v}, key)
    output = []
    counts = {'prices': 0, 'scores': 0, 'external': 0}
    for b, row in data['cells'].items():
        n = data['benchmarks'][b]['n']
        check('s51-xhigh' in row and n > 0, b)
        if b not in ('swev','deepswe','tb21'):
            check(set(row) == set(data['models']), b)
        for model, c in row.items():
            label = f'{b}/{model}'
            check(math.isfinite(c['score']) and 0 <= c['score'] <= 100, label)
            if c['origin'] == 'external':
                check(c['source'].startswith('https://') and c['cost_brl_per_1000'] is None, label)
                counts['external'] += 1
                continue
            if 'attempts_histogram' in c:
                hist = c['attempts_histogram']
                expected = data['benchmarks'][b].get('subitems', n)
                check(set(hist) <= {'1','2','3'} and sum(hist.values()) == expected, label)
                check(0 <= c['policy_zeros'] <= hist.get('3',0), label)
            if 'score_basis' in c:
                basis = c['score_basis']
                if b in ('draco','researchrubrics'):
                    check(len(basis['values']) == n and c['policy_zeros'] == 0, label)
                score = recompute(basis)
                check(math.isclose(score, c['score'], abs_tol=1e-9), label + ' score')
                counts['scores'] += 1
            elif model == 's51-xhigh':
                raise ValueError('Missing score basis for ' + b)
            p = data['pricing_per_million'][model]
            cost = price(c, p, n, data['fx_brl_per_usd'], data['input_cache_share'])
            check(math.isclose(cost, c['cost_brl_per_1000'], rel_tol=1e-9), label + ' cost')
            counts['prices'] += 1
        cell = row['s51-xhigh']
        cost = price(cell, data['pricing_per_million']['s51-xhigh'], n, data['fx_brl_per_usd'], hit)
        output.append((b, cell['score'], cost))
    check(counts == {'prices': 65, 'scores': 25, 'external': 5}, str(counts))
    return output, counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=float, default=.9, help='Fraction of input tokens served from cache')
    args = parser.parse_args()
    rows, counts = verify(hit=args.cache)
    print(f'S5.1 xhigh               Score    BRL/1000 (cache {args.cache:.0%})')
    for b, score, cost in rows:
        print(f'{b:<24} {score:6.2f}   {cost:10.2f}')
    print('Recomputed scores and costs, plus third-party references:', counts)
