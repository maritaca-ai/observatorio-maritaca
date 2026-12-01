"""Reproduce the four revised BLUEX scores offline, without credentials."""
import hashlib
import json
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[2] / 'src'))
from s5_nano.bluex_criteria import REVISION, align_checks, rubric_score


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    summary = read(ROOT / 'summary.json')
    aliases = read(ROOT / 'reviewed-aliases.json')
    comparison = read(ROOT.parent / 'results.json')
    assert summary['revision'] == REVISION
    assert summary['reviewed_aliases_sha256'] == sha(ROOT / 'reviewed-aliases.json')
    assert set(summary['models']) == set(comparison['models'])
    scores = {}
    for model, expected in summary['models'].items():
        path = ROOT / f'{model}.jsonl'
        assert sha(path) == expected['snapshot_sha256']
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        assert len(rows) == len({r['id'] for r in rows}) == 395
        old_scores, new_scores = [], []
        restored, replacements, changed = 0, 0, 0
        for row in rows:
            rubric = row['criteria']
            original = row['original_judgment']
            old = {c['criterion'].strip(): c for c in original['criteria_checks']}
            old_score = 10 * sum(bool(old.get(c, {}).get('is_met', False)) for c in rubric) / len(rubric)
            assert abs(old_score - row['original_score']) < 1e-10
            if 'replacement_judgment' in row:
                # Do not silently replace an otherwise valid legacy judgment.
                try:
                    align_checks(rubric, original, aliases=aliases.get(row['id'], {}))
                except ValueError:
                    pass
                else:
                    raise AssertionError('Replacement was not structurally necessary')
                checks = align_checks(rubric, row['replacement_judgment'])
                assert 1 <= row['replacement_attempts'] <= 3
                replacements += 1
            else:
                checks = align_checks(rubric, original, aliases=aliases.get(row['id'], {}))
                restored += sum(c['is_met'] for c in checks) - sum(bool(old.get(c, {}).get('is_met', False)) for c in rubric)
            score = rubric_score(checks)
            assert abs(score - row['score']) < 1e-10
            changed += abs(score - old_score) > 1e-10
            old_scores.append(old_score); new_scores.append(score)
        score = 10 * mean(new_scores)
        assert abs(10 * mean(old_scores) - expected['previous_score']) < 1e-10
        assert abs(score - expected['score']) < 1e-10
        assert abs(score - comparison['cells']['bluex_v2'][model]['score']) < 1e-10
        assert restored == expected['restored_positive_decisions']
        assert replacements == expected['rejudged_subitems'] == 1
        assert changed == expected['changed_subitems']
        scores[model] = score
    return scores


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
