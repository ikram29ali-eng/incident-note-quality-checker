"""Structured handoff validation, export, and publication boundaries."""
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from handoff import template, validate_handoff, render_handoff
from github_issue import main


def example():
    data=template()
    values={'event':'Fictional practice portal returned errors.', 'observed_at':'2026-12-20T10:00:00Z',
            'current_status':'Investigating in a fictional exercise.', 'impact':'Two fictional sessions failed.',
            'evidence':'Simulated trace T1 records three errors.', 'owner':'Exercise Team',
            'escalation':'Fictional lead notified.', 'next_action':'Compare simulated trace with baseline.',
            'next_update':'2026-12-20T10:30:00Z'}
    for key,value in values.items():data[key].update(state='known',value=value)
    return data

class HandoffTests(unittest.TestCase):
    def test_complete_document(self):
        data=example(); before=copy.deepcopy(data)
        self.assertEqual(validate_handoff(data)['documentation_status'],'FIELDS_RECORDED')
        self.assertIn('Exercise Team',render_handoff(data))
        self.assertEqual(data,before)

    def test_unknown_and_not_applicable_require_reason(self):
        for state in ('unknown','not_applicable'):
            data=example();data['evidence'].update(state=state,value='')
            self.assertTrue(validate_handoff(data)['errors'])
            data['evidence']['reason']='No collection in this fictional exercise.'
            self.assertFalse(validate_handoff(data)['errors'])
            self.assertIn('State: '+state,render_handoff(data))

    def test_partial_unknown_preserved(self):
        data=example();data['impact']['unresolved']='Affected region is not known.'
        result=validate_handoff(data)
        self.assertEqual(result['partial_fields'],['impact'])
        text=render_handoff(data)
        self.assertIn('Two fictional sessions failed.',text)
        self.assertIn('Affected region is not known.',text)

    def test_missing_invalid_and_conflicting_inputs(self):
        for change in ('missing','state','type','conflict','extra','empty'):
            data=example()
            if change=='missing':del data['owner']
            if change=='state':data['owner']['state']='probably'
            if change=='type':data['owner']['value']=42
            if change=='conflict':data['owner'].update(state='unknown',reason='Unassigned')
            if change=='extra':data['secret']='discard me'
            if change=='empty':data['owner']['value']='—'
            with self.subTest(change=change):
                self.assertTrue(validate_handoff(data)['errors'])
                with self.assertRaises(ValueError):render_handoff(data)

    def test_times(self):
        for time in ('2026-02-30T10:00:00Z','2026-12-20T25:00:00Z','2026-12-20T10:00:00','2026-12-20T09:00:00Z'):
            data=example();data['next_update']['value']=time
            self.assertTrue(validate_handoff(data)['errors'])
        data=example();data['next_update']['value']='2026-12-20T06:00:00-05:00'
        self.assertFalse(validate_handoff(data)['errors'])

    def test_no_silent_inference(self):
        data=example();data['owner']['value']='A fictional named team supplied by the writer'
        self.assertFalse(validate_handoff(data)['errors'])
        self.assertEqual(validate_handoff(None)['documentation_status'],'INCOMPLETE')
        self.assertTrue(validate_handoff(template())['errors'])

    @patch('github_issue.create_issue')
    def test_structured_preview_and_cancel(self,publish):
        with tempfile.TemporaryDirectory() as directory, patch('sys.stdout',new_callable=io.StringIO) as output:
            path=Path(directory)/'handoff.json';path.write_text(json.dumps(example()))
            args=['owner/repo','--handoff-file',str(path),'--title','Fictional handoff']
            self.assertEqual(main(args),0)
            self.assertIn('Fields recorded',output.getvalue())
            publish.assert_not_called()
            with patch('builtins.input',return_value='cancel'):
                self.assertEqual(main(args+['--publish']),0)
            publish.assert_not_called()

    @patch('github_issue.create_issue')
    def test_invalid_handoff_cannot_publish(self,publish):
        with tempfile.TemporaryDirectory() as directory, patch('sys.stderr',new_callable=io.StringIO):
            path=Path(directory)/'handoff.json';path.write_text('{}')
            self.assertEqual(main(['owner/repo','--handoff-file',str(path),'--title','Test','--publish']),1)
            publish.assert_not_called()

if __name__=='__main__':unittest.main()
