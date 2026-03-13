"""Pydantic schemas for SDLC artifacts and inter-phase communication."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class SDLCPhase(str, Enum):
    IDEATION = "ideation"
    REQUIREMENTS = "requirements"
    DESIGN = "design"
    IMPLEMENTATION = "implementation"
    CODE_REVIEW = "code_review"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    DEPLOYMENT = "deployment"


class Priority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class StoryPointEstimate(int, Enum):
    XS = 1
    S = 2
    M = 3
    L = 5
    XL = 8
    XXL = 13


class ReviewSeverity(str, Enum):
    BLOCKER = "blocker"
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    INFO = "info"


class TestType(str, Enum):
    UNIT = "unit"
    INTEGRATION = "integration"
    E2E = "e2e"
    PERFORMANCE = "performance"
    SECURITY = "security"
    UAT = "uat"


# ---------------------------------------------------------------------------
# Ideation & Brainstorming
# ---------------------------------------------------------------------------

class Idea(BaseModel):
    title: str
    description: str
    category: str = ""
    feasibility_score: float = Field(default=0.0, ge=0.0, le=10.0)
    impact_score: float = Field(default=0.0, ge=0.0, le=10.0)
    effort_estimate: str = ""
    risks: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)


class BrainstormSession(BaseModel):
    topic: str
    method: str = "open"  # scamper, six_hats, mind_map, open
    ideas: list[Idea] = Field(default_factory=list)
    decision_matrix: dict[str, Any] = Field(default_factory=dict)
    summary: str = ""


# ---------------------------------------------------------------------------
# Requirements
# ---------------------------------------------------------------------------

class Requirement(BaseModel):
    id: str
    title: str
    description: str
    type: str = "functional"  # functional, non_functional, business, regulatory
    priority: Priority = Priority.MEDIUM
    acceptance_criteria: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    source: str = ""


class UserStory(BaseModel):
    id: str
    epic: str = ""
    title: str
    as_a: str
    i_want: str
    so_that: str
    acceptance_criteria: list[str] = Field(default_factory=list)
    story_points: int = 0
    priority: Priority = Priority.MEDIUM
    labels: list[str] = Field(default_factory=list)
    tasks: list[str] = Field(default_factory=list)


class RequirementsDocument(BaseModel):
    title: str
    version: str = "1.0"
    requirements: list[Requirement] = Field(default_factory=list)
    user_stories: list[UserStory] = Field(default_factory=list)
    traceability_matrix: dict[str, list[str]] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)


# ---------------------------------------------------------------------------
# Design & Architecture
# ---------------------------------------------------------------------------

class APIEndpoint(BaseModel):
    method: str
    path: str
    summary: str
    request_body: dict[str, Any] = Field(default_factory=dict)
    response_schema: dict[str, Any] = Field(default_factory=dict)
    status_codes: dict[int, str] = Field(default_factory=dict)


class DatabaseEntity(BaseModel):
    name: str
    fields: list[dict[str, str]] = Field(default_factory=list)
    relationships: list[str] = Field(default_factory=list)
    indexes: list[str] = Field(default_factory=list)


class ArchitectureDesign(BaseModel):
    title: str
    style: str = ""  # monolith, microservices, serverless, event_driven
    components: list[dict[str, Any]] = Field(default_factory=list)
    api_endpoints: list[APIEndpoint] = Field(default_factory=list)
    database_entities: list[DatabaseEntity] = Field(default_factory=list)
    diagrams: dict[str, str] = Field(default_factory=dict)  # diagram_type -> mermaid/plantuml code
    tech_stack: dict[str, str] = Field(default_factory=dict)
    trade_offs: list[str] = Field(default_factory=list)
    adrs: list[dict[str, str]] = Field(default_factory=list)  # Architecture Decision Records


# ---------------------------------------------------------------------------
# Code Generation & Review
# ---------------------------------------------------------------------------

class GeneratedCode(BaseModel):
    file_path: str
    language: str
    content: str
    description: str = ""


class CodeReviewFinding(BaseModel):
    file_path: str
    line_range: str = ""
    severity: ReviewSeverity = ReviewSeverity.INFO
    category: str = ""  # bug, security, performance, style, design
    description: str
    suggestion: str = ""
    code_snippet: str = ""


class CodeReviewReport(BaseModel):
    summary: str
    findings: list[CodeReviewFinding] = Field(default_factory=list)
    overall_quality: float = Field(default=0.0, ge=0.0, le=10.0)
    approved: bool = False
    recommendations: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Testing
# ---------------------------------------------------------------------------

class TestCase(BaseModel):
    id: str
    title: str
    test_type: TestType = TestType.UNIT
    preconditions: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    expected_result: str = ""
    priority: Priority = Priority.MEDIUM
    linked_requirement: str = ""


class GeneratedTest(BaseModel):
    file_path: str
    language: str
    framework: str  # pytest, jest, junit, go_test, etc.
    content: str
    test_type: TestType = TestType.UNIT
    coverage_targets: list[str] = Field(default_factory=list)


class QualityReport(BaseModel):
    summary: str
    test_coverage: float = 0.0
    requirements_covered: list[str] = Field(default_factory=list)
    requirements_uncovered: list[str] = Field(default_factory=list)
    quality_gate_passed: bool = False
    findings: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Documentation
# ---------------------------------------------------------------------------

class DocumentationArtifact(BaseModel):
    title: str
    doc_type: str  # api, technical_design, adr, runbook, changelog, onboarding
    content: str
    format: str = "markdown"  # markdown, html, rst


# ---------------------------------------------------------------------------
# Jira Artifacts
# ---------------------------------------------------------------------------

class JiraIssue(BaseModel):
    key: str = ""
    issue_type: str = "Story"  # Epic, Story, Task, Sub-task, Bug
    summary: str
    description: str = ""
    priority: Priority = Priority.MEDIUM
    labels: list[str] = Field(default_factory=list)
    story_points: int | None = None
    parent_key: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    status: str = "To Do"


class JiraSyncResult(BaseModel):
    created: list[JiraIssue] = Field(default_factory=list)
    updated: list[JiraIssue] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
