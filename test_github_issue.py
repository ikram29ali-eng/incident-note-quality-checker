"""Offline contract and publication-boundary tests."""
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

from github_issue import GitHubIssueError, build_issue, create_issue, main, validate_repository


class IssueTests(unittest.TestCase):
    def test_draft_preserves_note_and_marks_gaps(self):
        draft = build_issue("Fictional service reported an error.", " Review ")
        self.assertEqual(draft['title'], 'Review')
        self.assertIn("Fictional service reported an error.", draft['body'])
        self.assertIn('[OWNER NEEDED]', draft['body'])
        self.assertIn('Clarification questions', draft['body'])

    def test_invalid_input(self):
        for repo in ('https://github.com/a/b', 'a/b/c', 'a/..', 'a/b?x=1'):
            with self.subTest(repo=repo), self.assertRaises(ValueError):
                validate_repository(repo)
        for note, title in (('', 'x'), ('note', ''), ('note', 'x'*257), ('x'*66000, 'x')):
            with self.assertRaises(ValueError):
                build_issue(note, title)

    @patch('github_issue.request.build_opener')
    def test_request_contract(self, build):
        response = MagicMock()
        response.status = 201
        response.read.return_value = b'{"number": 42}'
        build.return_value.open.return_value.__enter__.return_value = response
        issue = build_issue('Fictional service reported an error.', 'Test')
        self.assertEqual(create_issue('owner/repo', issue, 'test-token'), 'https://github.com/owner/repo/issues/42')
        req = build.return_value.open.call_args.args[0]
        self.assertEqual(req.full_url, 'https://api.github.com/repos/owner/repo/issues')
        self.assertEqual(req.method, 'POST')
        self.assertEqual(json.loads(req.data), issue)
        self.assertEqual(req.get_header('Authorization'), 'Bearer test-token')
        self.assertEqual(build.return_value.open.call_args.kwargs['timeout'], 20)

    @patch('github_issue.request.build_opener')
    def test_http_failures_do_not_leak_or_retry(self, build):
        for status in (301, 401, 403, 404, 422, 500):
            build.return_value.open.reset_mock()
            build.return_value.open.side_effect = HTTPError('url', status, 'secret-token', {}, io.BytesIO(b'private response'))
            with self.subTest(status=status), self.assertRaises(GitHubIssueError) as raised:
                create_issue('owner/repo', {'title': 'x', 'body': 'y'}, 'test-token')
            self.assertNotIn('secret-token', str(raised.exception))
            self.assertEqual(build.return_value.open.call_count, 1)

    @patch('github_issue.request.build_opener')
    def test_network_failure_warns_about_duplicates(self, build):
        build.return_value.open.side_effect = URLError('private detail')
        with self.assertRaisesRegex(GitHubIssueError, 'avoid duplicates'):
            create_issue('owner/repo', {'title': 'x', 'body': 'y'}, 'test-token')

    @patch('github_issue.request.build_opener')
    def test_missing_token_never_connects(self, build):
        with self.assertRaises(ValueError):
            create_issue('owner/repo', {'title': 'x', 'body': 'y'}, '')
        build.assert_not_called()

    @patch('github_issue.create_issue')
    @patch('builtins.input')
    def test_cli_preview_cancel_and_confirm(self, prompt, publish):
        with tempfile.TemporaryDirectory() as directory, patch('sys.stdout', new_callable=io.StringIO):
            note = Path(directory) / 'note.txt'
            note.write_text('Fictional service reported an error.', encoding='utf-8')
            args = ['owner/repo', '--note-file', str(note), '--title', 'Test']
            self.assertEqual(main(args), 0)
            publish.assert_not_called()
            prompt.assert_not_called()
            prompt.return_value = 'no'
            self.assertEqual(main(args + ['--publish']), 0)
            publish.assert_not_called()
            prompt.return_value = 'owner/repo'
            publish.return_value = 'https://github.com/owner/repo/issues/1'
            with patch.dict('os.environ', {'GITHUB_TOKEN': 'test-token'}):
                self.assertEqual(main(args + ['--publish']), 0)
            self.assertEqual(publish.call_args.args[0], 'owner/repo')
            self.assertEqual(publish.call_args.args[2], 'test-token')


if __name__ == '__main__':
    unittest.main()
