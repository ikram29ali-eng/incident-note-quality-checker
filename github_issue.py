"""Preview and explicitly publish a sanitized note review as a GitHub issue."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib import error, request

from quality_checker import check_note
from handoff import render_handoff


class GitHubIssueError(Exception):
    """An issue could not be confirmed as created."""


def build_issue(note: str, title: str) -> dict[str, str]:
    if not title.strip() or len(title) > 256:
        raise ValueError("Title must contain 1–256 characters.")
    if not note.strip():
        raise ValueError("Provide a fictional or sanitized note.")
    review = check_note(note)
    body = (
        "## Incident note quality review\n\n"
        f"Quality: {review['quality_level']}\n\n"
        f"Explicitly unknown areas: {', '.join(review['unknown_areas']) or 'None'}\n\n"
        f"Partially unknown areas: {', '.join(review['mixed_areas']) or 'None'}\n\n"
        "### Note and suggested improvements\n\n"
        f"{review['proposed_improved_note']}\n\n"
        "### Clarification questions\n\n"
        + ("\n".join(f"- {q}" for q in review['clarification_questions']) or "None")
        + "\n\nAdvisory review only; statements have not been independently verified.\n"
    )
    if len(body) > 65536:
        raise ValueError("Issue body exceeds 65,536 characters; shorten the note.")
    return {"title": title.strip(), "body": body}


def validate_repository(repository: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Repository must be owner/name, not a URL.")
    if repository.split("/")[1] in (".", ".."):
        raise ValueError("Invalid repository name.")


class _NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def create_issue(repository: str, issue: dict[str, str], token: str) -> str:
    validate_repository(repository)
    if not token.strip() or any(c in token for c in "\r\n"):
        raise ValueError("Set a valid GITHUB_TOKEN environment variable.")
    req = request.Request(
        f"https://api.github.com/repos/{repository}/issues",
        data=json.dumps(issue).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2026-03-10",
            "User-Agent": "incident-note-quality-checker",
        },
        method="POST",
    )
    try:
        # Do not forward credentials to redirects or retry non-idempotent POSTs.
        with request.build_opener(_NoRedirect()).open(req, timeout=20) as response:
            if response.status != 201:
                raise GitHubIssueError("Unexpected GitHub response; check the repository before retrying.")
            result = json.load(response)
        number = result.get("number")
        if type(number) is not int or number < 1:
            raise ValueError("Invalid issue response")
        return f"https://github.com/{repository}/issues/{number}"
    except error.HTTPError as exc:
        messages = {
            401: "Authentication failed; check GITHUB_TOKEN.",
            403: "Access denied or rate limited; check token permissions and GitHub limits.",
            404: "Repository unavailable; check its name, access, and whether issues are enabled.",
            422: "GitHub rejected the issue; check its title and body.",
        }
        raise GitHubIssueError(messages.get(exc.code, f"GitHub returned HTTP {exc.code}; check the repository before retrying.")) from None
    except (error.URLError, OSError, ValueError, TypeError, AttributeError) as exc:
        raise GitHubIssueError("Creation could not be confirmed; check the repository before retrying to avoid duplicates.") from None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", help="Destination owner/name")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--note-file", type=Path, help="UTF-8 fictional or sanitized note")
    source.add_argument("--handoff-file", type=Path, help="Structured handoff JSON")
    parser.add_argument("--title", required=True)
    parser.add_argument("--publish", action="store_true", help="Ask for confirmation after preview; otherwise preview only")
    args = parser.parse_args(argv)
    try:
        validate_repository(args.repository)
        if args.handoff_file:
            body = render_handoff(json.loads(args.handoff_file.read_text(encoding="utf-8")))
            if not args.title.strip() or len(args.title) > 256 or len(body) > 65536:
                raise ValueError("Issue title or handoff body is empty or too long.")
            issue = {"title": args.title.strip(), "body": body}
        else:
            issue = build_issue(args.note_file.read_text(encoding="utf-8"), args.title)
        print(f"Destination: https://github.com/{args.repository}\n")
        print(json.dumps(issue, indent=2, ensure_ascii=False))
        if not args.publish:
            print("\nPreview only. No request sent. Use --publish to review and confirm publication.")
            return 0
        print("\nThis sends the displayed content to GitHub, where repository readers can see it.")
        if input("Confirm the content is sanitized and type the destination owner/name to publish: ").strip() != args.repository:
            print("Cancelled. No request sent.")
            return 0
        print("Created: " + create_issue(args.repository, issue, os.environ.get("GITHUB_TOKEN", "")))
        return 0
    except (ValueError, OSError, EOFError, GitHubIssueError):
        # Report actionable integration errors without echoing tokens, file content, or server bodies.
        exc = sys.exc_info()[1]
        print(str(exc) if isinstance(exc, (ValueError, GitHubIssueError)) else "Unable to read input; no creation confirmed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
