import unittest
from quality_checker import check_note
from github_issue import build_issue

class MixedInformationTests(unittest.TestCase):
    def test_known_impact_keeps_unknown_duration(self):
        note = 'Impact: five users unable to connect; duration unknown.'
        result = check_note(note)
        self.assertEqual(result['area_status']['impact'], 'stated')
        self.assertIn('impact', result['mixed_areas'])
        self.assertIn('duration unknown', result['unknown_details']['impact'])
        self.assertIn('impact', result['follow_up_areas'])
        self.assertIn('[PARTIALLY UNKNOWN] impact', result['proposed_improved_note'])
        self.assertNotIn('[IMPACT NEEDED]', result['proposed_improved_note'])

    def test_supplied_trace_with_unavailable_logs(self):
        note = 'Evidence: no logs available, but trace T9 shows connection errors.'
        result = check_note(note)
        self.assertEqual(result['area_status']['evidence'], 'stated')
        self.assertIn('evidence', result['mixed_areas'])
        self.assertIn('[PARTIALLY UNKNOWN] evidence', build_issue(note, 'Fictional review')['body'])

    def test_future_evidence_not_available(self):
        result = check_note('Evidence: logs will be collected tomorrow.')
        self.assertEqual(result['area_status']['evidence'], 'explicitly_unknown')

    def test_handover_without_completion_is_not_accepted(self):
        result = check_note('Previous owner: A. Handover pending. Current owner: B.')
        self.assertIn('ownership', result['conflicting_areas'])
