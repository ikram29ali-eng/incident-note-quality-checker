"""Focused regressions for the fifth evaluation's three failures."""
import unittest
from quality_checker import check_note

class LatestRegressions(unittest.TestCase):
    def test_future_show_does_not_supply_recorded_evidence(self):
        result=check_note('Evidence: log S5 will show recorded failures after collection tomorrow.')
        self.assertEqual(result['area_status']['evidence'],'explicitly_unknown')
        self.assertIn('evidence',result['follow_up_areas'])

    def test_unknown_region_preserves_known_impact(self):
        result=check_note('Impact: two users unable to load exercises; affected region unknown.')
        self.assertEqual(result['area_status']['impact'],'stated')
        self.assertIn('impact',result['mixed_areas'])
        self.assertIn('affected region unknown',result['unknown_details']['impact'])
        self.assertIn('[PARTIALLY UNKNOWN] impact',result['proposed_improved_note'])

    def test_dash_owner_is_missing(self):
        result=check_note('Owner: -.')
        self.assertEqual(result['area_status']['ownership'],'missing')
        self.assertIn('ownership',result['follow_up_areas'])
