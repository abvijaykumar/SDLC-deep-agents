"""Tests for Pydantic schemas."""

import pytest

from sdlc_agent.models.schemas import (
    APIEndpoint,
    ArchitectureDesign,
    BrainstormSession,
    CodeReviewFinding,
    CodeReviewReport,
    DatabaseEntity,
    DocumentationArtifact,
    GeneratedCode,
    GeneratedTest,
    Idea,
    JiraIssue,
    JiraSyncResult,
    Priority,
    QualityReport,
    Requirement,
    RequirementsDocument,
    ReviewSeverity,
    SDLCPhase,
    TestCase,
    TestType,
    UserStory,
)


class TestEnums:
    def test_sdlc_phases(self):
        assert SDLCPhase.IDEATION.value == "ideation"
        assert SDLCPhase.REQUIREMENTS.value == "requirements"
        assert SDLCPhase.DESIGN.value == "design"
        assert SDLCPhase.IMPLEMENTATION.value == "implementation"
        assert SDLCPhase.CODE_REVIEW.value == "code_review"
        assert SDLCPhase.TESTING.value == "testing"
        assert SDLCPhase.DOCUMENTATION.value == "documentation"
        assert SDLCPhase.DEPLOYMENT.value == "deployment"

    def test_priority(self):
        assert Priority.CRITICAL.value == "critical"
        assert Priority.HIGH.value == "high"

    def test_review_severity(self):
        assert ReviewSeverity.BLOCKER.value == "blocker"

    def test_test_type(self):
        assert TestType.UNIT.value == "unit"
        assert TestType.E2E.value == "e2e"


class TestIdeationSchemas:
    def test_idea_creation(self):
        idea = Idea(
            title="Test Idea",
            description="A test idea",
            feasibility_score=7.5,
            impact_score=8.0,
        )
        assert idea.title == "Test Idea"
        assert idea.feasibility_score == 7.5

    def test_idea_score_bounds(self):
        with pytest.raises(Exception):
            Idea(title="Bad", description="test", feasibility_score=11.0)

    def test_brainstorm_session(self):
        session = BrainstormSession(
            topic="Test Topic",
            method="scamper",
            ideas=[Idea(title="Idea 1", description="Desc")],
            summary="Test summary",
        )
        assert session.topic == "Test Topic"
        assert len(session.ideas) == 1


class TestRequirementsSchemas:
    def test_requirement(self):
        req = Requirement(
            id="REQ-001",
            title="Test Requirement",
            description="A test requirement",
            type="functional",
            priority=Priority.HIGH,
            acceptance_criteria=["Given X, When Y, Then Z"],
        )
        assert req.id == "REQ-001"
        assert req.priority == Priority.HIGH

    def test_user_story(self):
        story = UserStory(
            id="US-001",
            title="User Login",
            as_a="registered user",
            i_want="to log in with my credentials",
            so_that="I can access my dashboard",
            story_points=3,
            acceptance_criteria=["Given valid credentials, When I submit, Then I see dashboard"],
        )
        assert story.as_a == "registered user"
        assert story.story_points == 3

    def test_requirements_document(self):
        doc = RequirementsDocument(
            title="Test Requirements",
            requirements=[
                Requirement(id="REQ-001", title="Test", description="Desc"),
            ],
            user_stories=[
                UserStory(id="US-001", title="Test", as_a="user", i_want="x", so_that="y"),
            ],
        )
        assert len(doc.requirements) == 1
        assert len(doc.user_stories) == 1


class TestDesignSchemas:
    def test_api_endpoint(self):
        ep = APIEndpoint(
            method="POST",
            path="/api/users",
            summary="Create user",
            status_codes={201: "Created", 400: "Bad Request"},
        )
        assert ep.method == "POST"
        assert 201 in ep.status_codes

    def test_database_entity(self):
        entity = DatabaseEntity(
            name="User",
            fields=[{"name": "id", "type": "UUID"}, {"name": "email", "type": "VARCHAR(255)"}],
            relationships=["User ||--o{ Order"],
        )
        assert entity.name == "User"
        assert len(entity.fields) == 2

    def test_architecture_design(self):
        arch = ArchitectureDesign(
            title="E-Commerce Platform",
            style="microservices",
            tech_stack={"backend": "Python/FastAPI", "database": "PostgreSQL"},
        )
        assert arch.style == "microservices"


class TestCodeSchemas:
    def test_generated_code(self):
        code = GeneratedCode(
            file_path="src/main.py",
            language="python",
            content="print('hello')",
            description="Entry point",
        )
        assert code.language == "python"

    def test_code_review_finding(self):
        finding = CodeReviewFinding(
            file_path="src/main.py",
            line_range="10-15",
            severity=ReviewSeverity.MAJOR,
            category="security",
            description="SQL injection vulnerability",
            suggestion="Use parameterized queries",
        )
        assert finding.severity == ReviewSeverity.MAJOR

    def test_code_review_report(self):
        report = CodeReviewReport(
            summary="Good overall quality",
            overall_quality=7.5,
            approved=True,
            findings=[],
        )
        assert report.approved is True


class TestTestingSchemas:
    def test_test_case(self):
        tc = TestCase(
            id="TC-001",
            title="Login with valid credentials",
            test_type=TestType.INTEGRATION,
            preconditions=["User exists in database"],
            steps=["Submit credentials", "Check response"],
            expected_result="200 OK with JWT token",
        )
        assert tc.test_type == TestType.INTEGRATION

    def test_generated_test(self):
        test = GeneratedTest(
            file_path="tests/test_auth.py",
            language="python",
            framework="pytest",
            content="def test_login(): pass",
            test_type=TestType.UNIT,
        )
        assert test.framework == "pytest"

    def test_quality_report(self):
        report = QualityReport(
            summary="All tests pass",
            test_coverage=85.5,
            quality_gate_passed=True,
        )
        assert report.test_coverage == 85.5


class TestJiraSchemas:
    def test_jira_issue(self):
        issue = JiraIssue(
            key="PROJ-123",
            issue_type="Story",
            summary="Implement login",
            priority=Priority.HIGH,
            story_points=5,
        )
        assert issue.key == "PROJ-123"

    def test_jira_sync_result(self):
        result = JiraSyncResult(
            created=[JiraIssue(summary="Test")],
            errors=["Connection failed"],
        )
        assert len(result.created) == 1
        assert len(result.errors) == 1
