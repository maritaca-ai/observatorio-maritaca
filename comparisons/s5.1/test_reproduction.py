"""Offline checks. The research simulations use synthetic responses only."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import verify

sys.path.insert(0, str(Path(__file__).resolve().parent/'research'))
import run
from draco_benchmark.api import make_body


class ResultsTest(unittest.TestCase):
    def test_reference_and_cache(self):
        rows, stats = verify.verify()
        self.assertEqual(len(rows), 15)
        self.assertEqual(stats, {'prices': 65, 'scores': 25, 'external': 5})
        uncached, _ = verify.verify(hit=0)
        self.assertTrue(all(a[2] > b[2] for a, b in zip(uncached, rows)))
        with self.assertRaises(ValueError):
            verify.verify(hit=1.01)

    def test_tiers_and_imputation(self):
        cell = dict(usage={'regular': [1000, 500], 'long': [200, 100]},
                    imputed_calls=1, measured_calls=2, estimated=True)
        pricing = dict(currency='USD', regular=[2, 1, 4], long=[3, 2, 6])
        self.assertAlmostEqual(verify.price(cell, pricing, 2, 5, .5),
                               (1500 + 2000 + 500 + 600) * 1.5 * 5 / 2000)
        cell['estimated'] = False
        with self.assertRaises(ValueError):
            verify.price(cell, pricing, 2, 5, .5)

    def test_signed_grades(self):
        criteria = [dict(weight=2), dict(weight=-1)]
        self.assertEqual(run.core.score(criteria, ['UNMET', 'MET'])['score'], 0)
        self.assertEqual(run.rr.question_score(criteria, [0, 1]), -50)

    def test_s51_body(self):
        _, body = make_body('openai', 'S5.1', 'xhigh', [], 65536)
        self.assertEqual(body['presence_penalty'], 1.5)
        self.assertEqual(body['thinking_token_budget'], -1)
        self.assertEqual(body['reasoning_effort'], 'xhigh')
        self.assertEqual(body['max_tokens'], 65536)

    def test_semantic_retries(self):
        for b in ('draco', 'researchrubrics'):
            for selected in (1, 2, 3, None):
                with self.subTest(benchmark=b, selected=selected), tempfile.TemporaryDirectory() as tmp:
                    self.replay(Path(tmp), b, selected)

    def replay(self, root, b, selected):
        args = SimpleNamespace(benchmark=b, model='s51', inputs=root, workers=1, judge_workers=1)
        case = dict(id='id', sample_id='id', prompt='test')
        cid, name = run.identity(b, case, 'S5.1')
        seen = []

        async def generate(benchmark, task, folder, a):
            seen.append(folder.name)
            ok = len(seen) == selected
            choice = dict(finish_reason='stop' if ok else 'length', message={'content': 'answer'})
            response = dict(model=a.model, choices=[choice])
            receipt = folder/'generation_attempts'/name/'0000/0001.json'
            run.freeze(receipt, dict(request={'model': a.model}, response=response))
            if not ok:
                raise RuntimeError('output limit')
            run.freeze(folder/'research_sessions'/name/'complete.json', dict(response=response))
            if b == 'draco':
                run.core.store_report(folder, cid, a.model, 'answer')
            else:
                run.rr.store_answer(folder, task, 'answer')

        with patch.object(run, 'generate_case', generate):
            asyncio.run(run.one(args, root, case))
            asyncio.run(run.one(args, root, case))
        self.assertEqual(len(seen), selected or 3)
        row = run.read_json(root/'answers'/f'{name}.json')
        self.assertEqual(run.verify_decision(root, name, row), selected is None)
        if selected != 1:
            receipt = root/'reruns'/name/'1/generation_attempts'/name/'0000/0001.json'
            receipt.write_text(json.dumps({'tampered': True}))
            with self.assertRaises(ValueError):
                run.verify_decision(root, name, row)

    def test_transport_failure_cannot_be_a_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = SimpleNamespace(benchmark='draco', model='s51', inputs=root, workers=1, judge_workers=1)
            with patch.object(run, 'generate_case', side_effect=RuntimeError('transport')):
                with self.assertRaises(RuntimeError):
                    asyncio.run(run.one(args, root, {'id': 'example'}))
            self.assertFalse((root/'answers').exists())


if __name__ == '__main__':
    unittest.main()
