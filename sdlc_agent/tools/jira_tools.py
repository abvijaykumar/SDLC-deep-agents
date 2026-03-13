"""Jira integration tools for issue management."""

from __future__ import annotations

from langchain_core.tools import tool

from sdlc_agent.config import get_settings


def _get_jira_client():
    """Lazy-load Jira client to avoid import errors when Jira is not configured."""
    from jira import JIRA

    settings = get_settings()
    cfg = settings.jira
    if not cfg.is_configured:
        raise RuntimeError(
            "Jira is not configured. Set JIRA_SERVER, JIRA_EMAIL, JIRA_API_TOKEN, "
            "and JIRA_PROJECT_KEY environment variables."
        )
    return JIRA(server=cfg.server, basic_auth=(cfg.email, cfg.api_token))


@tool
def create_jira_epic(summary: str, description: str, labels: list[str] | None = None) -> str:
    """Create a Jira Epic.

    Args:
        summary: Epic summary/title.
        description: Detailed description of the epic.
        labels: Optional list of labels to apply.
    """
    try:
        client = _get_jira_client()
        settings = get_settings()
        fields = {
            "project": {"key": settings.jira.project_key},
            "summary": summary,
            "description": description,
            "issuetype": {"name": "Epic"},
        }
        if labels:
            fields["labels"] = labels
        issue = client.create_issue(fields=fields)
        return f"Created Epic: {issue.key} - {summary}"
    except Exception as e:
        return f"Error creating epic: {e}"


@tool
def create_jira_story(
    summary: str,
    description: str,
    acceptance_criteria: str = "",
    story_points: int | None = None,
    epic_key: str = "",
    labels: list[str] | None = None,
    priority: str = "Medium",
) -> str:
    """Create a Jira Story, optionally linked to an Epic.

    Args:
        summary: Story summary/title.
        description: Detailed description.
        acceptance_criteria: Acceptance criteria text (appended to description).
        story_points: Story point estimate.
        epic_key: Parent epic key to link to.
        labels: Optional list of labels.
        priority: Priority level (Highest, High, Medium, Low, Lowest).
    """
    try:
        client = _get_jira_client()
        settings = get_settings()

        full_description = description
        if acceptance_criteria:
            full_description += f"\n\n*Acceptance Criteria:*\n{acceptance_criteria}"

        fields = {
            "project": {"key": settings.jira.project_key},
            "summary": summary,
            "description": full_description,
            "issuetype": {"name": "Story"},
            "priority": {"name": priority},
        }
        if labels:
            fields["labels"] = labels
        if story_points is not None:
            fields["story_points"] = story_points
        if epic_key:
            fields["parent"] = {"key": epic_key}

        issue = client.create_issue(fields=fields)
        return f"Created Story: {issue.key} - {summary}"
    except Exception as e:
        return f"Error creating story: {e}"


@tool
def create_jira_task(
    summary: str,
    description: str,
    parent_key: str = "",
    labels: list[str] | None = None,
) -> str:
    """Create a Jira Task or Sub-task.

    Args:
        summary: Task summary/title.
        description: Detailed description.
        parent_key: Parent issue key (makes it a sub-task).
        labels: Optional list of labels.
    """
    try:
        client = _get_jira_client()
        settings = get_settings()

        issue_type = "Sub-task" if parent_key else "Task"
        fields = {
            "project": {"key": settings.jira.project_key},
            "summary": summary,
            "description": description,
            "issuetype": {"name": issue_type},
        }
        if parent_key:
            fields["parent"] = {"key": parent_key}
        if labels:
            fields["labels"] = labels

        issue = client.create_issue(fields=fields)
        return f"Created {issue_type}: {issue.key} - {summary}"
    except Exception as e:
        return f"Error creating task: {e}"


@tool
def search_jira_issues(jql: str, max_results: int = 20) -> str:
    """Search Jira issues using JQL.

    Args:
        jql: JQL query string.
        max_results: Maximum number of results to return.
    """
    try:
        client = _get_jira_client()
        issues = client.search_issues(jql, maxResults=max_results)
        if not issues:
            return "No issues found matching the query."
        results = []
        for issue in issues:
            results.append(
                f"{issue.key} [{issue.fields.status.name}] "
                f"({issue.fields.priority.name}) - {issue.fields.summary}"
            )
        return "\n".join(results)
    except Exception as e:
        return f"Error searching issues: {e}"


@tool
def update_jira_issue(
    issue_key: str,
    summary: str = "",
    description: str = "",
    status: str = "",
    labels: list[str] | None = None,
) -> str:
    """Update an existing Jira issue.

    Args:
        issue_key: The issue key (e.g., PROJ-123).
        summary: New summary (leave empty to keep current).
        description: New description (leave empty to keep current).
        status: Transition to this status (leave empty to keep current).
        labels: New labels (leave empty to keep current).
    """
    try:
        client = _get_jira_client()
        issue = client.issue(issue_key)

        fields = {}
        if summary:
            fields["summary"] = summary
        if description:
            fields["description"] = description
        if labels is not None:
            fields["labels"] = labels

        if fields:
            issue.update(fields=fields)

        if status:
            transitions = client.transitions(issue)
            target = next(
                (t for t in transitions if t["name"].lower() == status.lower()),
                None,
            )
            if target:
                client.transition_issue(issue, target["id"])
            else:
                available = [t["name"] for t in transitions]
                return (
                    f"Updated fields for {issue_key}, but status '{status}' not available. "
                    f"Available transitions: {available}"
                )

        return f"Updated {issue_key} successfully."
    except Exception as e:
        return f"Error updating issue: {e}"


JIRA_TOOLS = [
    create_jira_epic,
    create_jira_story,
    create_jira_task,
    search_jira_issues,
    update_jira_issue,
]
