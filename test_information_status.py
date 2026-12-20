"""Regression checks for documented gaps, unknowns, and causal wording."""
import unittest
from quality_checker import check_note

COMPLETE = ('At 10:00 UTC, the fictional service returned 503. Current status: investigating. '
            'Impact: users unable to log in. Evidence: a log recorded three 503 responses. '
            'Escalation: support lead notified. Owner: Team A. '
            'Next step: review logs and provide an update at 10:30 UTC.')

class InformationTests(unittest.TestCase):
    def test_unknown_example_is_not_good(self):
        result = check_note('Impact unknown. No logs available. Owner: unassigned. '
                            'Escalation not recorded. Next step: undecided.')
        self.assertEqual(result['quality_level'], 'NEEDS_IMPROVEMENT')
        for area in ('impact', 'evidence', 'ownership', 'escalation', 'next_steps'):
            self.assertEqual(result['area_status'][area], 'explicitly_unknown')
            self.assertNotIn(area, result['missing_areas'])
            self.assertIn(area, result['follow_up_areas'])

    def test_unknown_annotation_and_questions(self):
        result = check_note(COMPLETE.replace('Owner: Team A', 'Owner: unassigned'))
        self.assertIn('[EXPLICITLY UNKNOWN] ownership', result['proposed_improved_note'])
        self.assertNotIn('[OWNER NEEDED]', result['proposed_improved_note'])
        self.assertTrue(result['clarification_questions'])

    def test_original_false_good_example(self):
        note = ('At 10:00 UTC, the service returned 503. Impact: users unable to log in. '
                'Evidence: observed error. Escalation: support lead notified. '
                'Owner: Team A. Next step: will review logs. Root cause: database failure.')
        result = check_note(note)
        self.assertNotEqual(result['quality_level'], 'GOOD')
        self.assertIn('current_status', result['missing_details'])
        self.assertIn('next_steps', result['follow_up_areas'])
        self.assertTrue(result['unsupported_assumptions'])

    def test_complete_note(self):
        result = check_note(COMPLETE)
        self.assertEqual(result['quality_level'], 'GOOD')
        self.assertEqual(result['missing_details'], [])

    def test_root_cause_label_requires_review(self):
        result = check_note(COMPLETE + ' Root cause: database failure.')
        self.assertEqual(result['unsupported_assumptions'], ['Root cause: database failure.'])
        self.assertNotEqual(result['quality_level'], 'GOOD')

    def test_qualified_root_cause(self):
        result = check_note(COMPLETE + ' Root cause: suspected database failure.')
        self.assertEqual(result['unsupported_assumptions'], [])

    def test_missing_owner_differs_from_unassigned(self):
        for value, status in (('', 'missing'), ('unassigned', 'explicitly_unknown'), ('Team A', 'stated')):
            with self.subTest(value=value):
                result=check_note(COMPLETE.replace('Owner: Team A.', 'Owner: '+value+'.'))
                self.assertEqual(result['area_status']['ownership'], status)

    def test_substance_requires_time_and_current_status(self):
        result=check_note('The fictional training dashboard returned an error for users.')
        self.assertIn('observation_time', result['missing_details'])
        self.assertIn('current_status', result['missing_details'])

    def test_action_needs_update_point(self):
        result=check_note(COMPLETE.replace(' and provide an update at 10:30 UTC', ''))
        self.assertEqual(result['area_status']['next_steps'], 'stated')
        self.assertIn('next_steps', result['follow_up_areas'])
        self.assertNotEqual(result['quality_level'], 'GOOD')

    def test_no_logs_not_evidence(self):
        result=check_note(COMPLETE.replace('a log recorded three 503 responses', 'no logs available'))
        self.assertEqual(result['area_status']['evidence'], 'explicitly_unknown')

    def test_qualifier_is_not_substring(self):
        result=check_note(COMPLETE + ' Root cause: the mayday service failed.')
        self.assertTrue(result['unsupported_assumptions'])

if __name__ == '__main__':
    unittest.main()
