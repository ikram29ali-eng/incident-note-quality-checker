"""Focused parsing tests beyond the accumulated note corpus."""
import unittest
from quality_checker import check_note

class ParsingRulesTests(unittest.TestCase):
    def test_mixed_evidence_is_order_independent(self):
        statements=['Evidence: log A7 recorded errors', 'Measurements are planned for tomorrow']
        for ordered in (statements, list(reversed(statements))):
            result=check_note('; '.join(ordered)+'.')
            self.assertEqual(result['area_status']['evidence'],'stated')
            self.assertIn('evidence',result['mixed_areas'])
            self.assertTrue(result['unknown_details']['evidence'])

    def test_negated_transfer_never_resolves_conflict(self):
        for negation in ('No ownership transferred', 'Ownership never transferred', 'Ownership did not transfer'):
            result=check_note(f'Owner: A. {negation} to B at 12:00 UTC. B accepted. Owner: B.')
            self.assertEqual(result['conflicting_areas'],['ownership'])

    def test_every_owner_transition_needs_resolution(self):
        result=check_note('Owner: A. Ownership transferred to B at 12:00 UTC. B accepted. Owner: B. Owner: C.')
        self.assertEqual(result['conflicting_areas'],['ownership'])

    def test_negated_service_event_does_not_negate_supplied_log(self):
        result=check_note('Evidence: log A7 recorded that users could not open the dashboard.')
        self.assertEqual(result['area_status']['evidence'],'stated')
