import copy
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from s5_nano.bluex_criteria import align_checks, identified_request, judge_item, rubric_score


class CriteriaTests(unittest.TestCase):
    criteria = ['Cita dois exemplos.', 'Explica os dois exemplos.']

    def parsed(self):
        return {'criteria_checks': [
            {'criterion_id': 'c002', 'criterion': 'Texto abreviado', 'is_met': False, 'justification': 'Ausente'},
            {'criterion_id': 'c001', 'criterion': 'Cita dois exemplos', 'is_met': True, 'justification': 'Presente'}]}

    def test_reordered_and_paraphrased_labels_keep_decisions(self):
        checks = align_checks(self.criteria, self.parsed())
        self.assertEqual([c['is_met'] for c in checks], [True, False])
        self.assertEqual(rubric_score(checks), 5)

    def test_missing_extra_duplicate_unknown_and_nonboolean_rejected(self):
        valid = self.parsed()
        invalid = [valid['criteria_checks'][:1], valid['criteria_checks'] * 2]
        for key, value in [('criterion_id', 'c001'), ('criterion_id', 'c999'), ('is_met', 'false')]:
            checks = copy.deepcopy(valid['criteria_checks']); checks[0][key] = value; invalid.append(checks)
        for checks in invalid:
            with self.subTest(checks=checks), self.assertRaises(ValueError):
                align_checks(self.criteria, {'criteria_checks': checks})

    def test_legacy_alias_is_explicit_and_not_positional_or_fuzzy(self):
        parsed = self.parsed()
        for c in parsed['criteria_checks']: c.pop('criterion_id')
        with self.assertRaises(ValueError): align_checks(self.criteria, parsed, aliases={})
        aliases = {'Cita dois exemplos': 'c001', 'Texto abreviado': 'c002'}
        self.assertEqual(rubric_score(align_checks(self.criteria, parsed, aliases=aliases)), 5)
        with self.assertRaises(ValueError): align_checks(self.criteria, parsed)
        with self.assertRaises(ValueError): align_checks(self.criteria, parsed, aliases={'Cita dois exemplos.': 'c002'})

    def test_shape_errors_are_retried_and_exhaustion_scores_zero(self):
        q = dict(question_id='q', university='usp', year=2023, subject='math', question_text='Question')
        sub = dict(id='q_a', label='a', text='Subquestion', expected_answer='Answer', criteria=self.criteria)
        item = dict(question=q, sub=sub, prompt='Original candidate prompt', response='Answer', finish_reason='stop', error=None)
        schema = {'properties': {'criteria_checks': {'items': {'properties': {}, 'required': []}}}}
        malformed = SimpleNamespace(output_text=json.dumps({'criteria_checks': []}))
        valid = SimpleNamespace(output_text=json.dumps(self.parsed()))
        call = Mock(side_effect=[malformed, valid]); client = SimpleNamespace(responses=SimpleNamespace(create=call))
        kwargs = dict(client=client, model_name='test', prompt_builder=lambda *args: 'Original judge prompt', instructions='Judge', schema=schema, sleep=lambda _: None)
        result = judge_item(item, **kwargs)
        self.assertEqual(result['score'], 5); self.assertEqual(result['judge_attempts'], 2)
        self.assertEqual(call.call_args_list[0], call.call_args_list[1])
        call.side_effect = [malformed] * 3; call.reset_mock()
        result = judge_item(item, **kwargs)
        self.assertEqual(call.call_count, 3); self.assertEqual(result['score'], 0)
        self.assertTrue(result['judge_error'])
        self.assertEqual(schema['properties']['criteria_checks']['items']['required'], [])

    def test_similar_criteria_are_distinct(self):
        criteria = ['Cita dois exemplos.', 'Cita três exemplos.']
        checks = align_checks(criteria, self.parsed())
        self.assertEqual([c['criterion'] for c in checks], criteria)


if __name__ == '__main__': unittest.main()
