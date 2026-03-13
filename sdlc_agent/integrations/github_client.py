"""GitHub integration client for PR and issue management."""

from __future__ import annotations

import structlog

from sdlc_agent.config import GitHubConfig, get_settings

logger = structlog.get_logger()


class GitHubClient:
    """High-level client for GitHub operations."""

    def __init__(self, config: GitHubConfig | None = None):
        self._config = config or get_settings().github
        self._client = None
        self._repo = None

    @property
    def repo(self):
        if self._repo is None:
            from github import Github

            if not self._config.is_configured:
                raise RuntimeError("GitHub is not configured.")
            self._client = Github(self._config.token)
            self._repo = self._client.get_repo(self._config.repo)
        return self._repo

    def create_pull_request(
        self,
        title: str,
        body: str,
        head: str,
        base: str = "main",
        labels: list[str] | None = None,
    ) -> str:
        """Create a pull request.

        Returns:
            The PR URL.
        """
        pr = self.repo.create_pull(title=title, body=body, head=head, base=base)
        if labels:
            pr.add_to_labels(*labels)
        logger.info("Created PR", number=pr.number, url=pr.html_url)
        return pr.html_url

    def create_issue(
        self,
        title: str,
        body: str,
        labels: list[str] | None = None,
        assignees: list[str] | None = None,
    ) -> str:
        """Create a GitHub issue.

        Returns:
            The issue URL.
        """
        issue = self.repo.create_issue(
            title=title,
            body=body,
            labels=labels or [],
            assignees=assignees or [],
        )
        logger.info("Created issue", number=issue.number, url=issue.html_url)
        return issue.html_url

    def get_open_prs(self, state: str = "open") -> list[dict]:
        """Get list of pull requests."""
        prs = self.repo.get_pulls(state=state)
        return [
            {
                "number": pr.number,
                "title": pr.title,
                "url": pr.html_url,
                "author": pr.user.login,
                "created_at": pr.created_at.isoformat(),
            }
            for pr in prs[:25]
        ]
