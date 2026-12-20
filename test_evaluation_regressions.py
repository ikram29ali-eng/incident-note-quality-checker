"""Regression expectations from the wider fictional-note evaluation."""
import json
from pathlib import Path
import unittest
from quality_checker import check_note

class EvaluationRegressions(unittest.TestCase):
    def test_cases(self):
        cases=json.loads(Path(__file__).with_name('evaluation_regressions.json').read_text())
        for case in cases:
            with self.subTest(case=case['name']):
                result=check_note(case['note'])
                if case['field']=='has_unsupported':
                    actual=bool(result['unsupported_assumptions'])
                else:
                    actual=result
                    for key in case['field'].split('.'):
                        actual=actual[key]
                self.assertEqual(actual,case['expected'])
