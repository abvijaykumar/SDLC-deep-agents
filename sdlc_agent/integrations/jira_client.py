"""High-level Jira integration client for bulk operations."""

from __future__ import annotations

import structlog

from sdlc_agent.config import JiraConfig, get_settings
from sdlc_agent.models.schemas import JiraIssue, JiraSyncResult, UserStory

logger = structlog.get_logger()


class JiraClient:
    """High-level client for syncing SDLC artifacts to Jira."""

    def __init__(self, config: JiraConfig | None = None):
        self._config = config or get_settings().jira
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from jira import JIRA

            if not self._config.is_configured:
                raise RuntimeError("Jira is not configured.")
            self._client = JIRA(
                server=self._config.server,
                basic_auth=(self._config.email, self._config.api_token),
            )
        return self._client

    def sync_user_stories(
        self,
        stories: list[UserStory],
        epic_key: str = "",
    ) -> JiraSyncResult:
        """Create or update Jira issues from a list of user stories."""
        result = JiraSyncResult()

        for story in stories:
            try:
                description = (
                    f"*As a* {story.as_a}\n"
                    f"*I want* {story.i_want}\n"
                    f"*So that* {story.so_that}\n\n"
                )
                if story.acceptance_criteria:
                    description += "*Acceptance Criteria:*\n"
                    for ac in story.acceptance_criteria:
                        description += f"* {ac}\n"

                fields: dict = {
                    "project": {"key": self._config.project_key},
                    "summary": story.title,
                    "description": description,
                    "issuetype": {"name": "Story"},
                    "priority": {"name": story.priority.value.capitalize()},
                }
                if story.labels:
                    fields["labels"] = story.labels
                if epic_key:
                    fields["parent"] = {"key": epic_key}

                issue = self.client.create_issue(fields=fields)
                jira_issue = JiraIssue(
                    key=issue.key,
                    issue_type="Story",
                    summary=story.title,
                    description=description,
                    priority=story.priority,
                    labels=story.labels,
                    story_points=story.story_points,
                    acceptance_criteria=story.acceptance_criteria,
                )
                result.created.append(jira_issue)
                logger.info("Created Jira story", key=issue.key, title=story.title)

                # Create sub-tasks for each task in the story
                for task_desc in story.tasks:
                    task_fields = {
                        "project": {"key": self._config.project_key},
                        "summary": task_desc,
                        "description": task_desc,
                        "issuetype": {"name": "Sub-task"},
                        "parent": {"key": issue.key},
                    }
                    sub = self.client.create_issue(fields=task_fields)
                    logger.info("Created sub-task", key=sub.key, parent=issue.key)

            except Exception as e:
                error_msg = f"Error syncing story '{story.title}': {e}"
                result.errors.append(error_msg)
                logger.error("Jira sync error", error=error_msg)

        return result

    def create_epic(self, summary: str, description: str) -> str:
        """Create a Jira epic and return its key."""
        fields = {
            "project": {"key": self._config.project_key},
            "summary": summary,
            "description": description,
            "issuetype": {"name": "Epic"},
        }
        issue = self.client.create_issue(fields=fields)
        logger.info("Created Jira epic", key=issue.key)
        return issue.key
