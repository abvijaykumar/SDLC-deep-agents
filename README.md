# SDLC Deep Agent

An advanced AI-powered system that automates the full **Software Development Life Cycle** (SDLC) using **LangGraph**, **LangChain**, and **LangSmith**.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    SDLC Deep Agent Graph                        │
│                                                                 │
│  ┌──────────────┐                                               │
│  │ Orchestrator  │◄─────────────────────────────────┐           │
│  │  (Router)     │                                   │           │
│  └──────┬───────┘                                   │           │
│         │ route_to_phase                             │           │
│         ▼                                            │           │
│  ┌──────────────────────────────────────────────┐   │           │
│  │              Phase Nodes                      │   │           │
│  │                                               │   │           │
│  │  ┌──────────┐  ┌──────────────┐  ┌────────┐ │   │           │
│  │  │ Ideation │  │ Requirements │  │ Design │ │   │           │
│  │  └──────────┘  └──────────────┘  └────────┘ │   │           │
│  │                                               │   │           │
│  │  ┌────────────────┐  ┌─────────────┐         │   │           │
│  │  │ Implementation │  │ Code Review │         │   │ continue  │
│  │  └────────────────┘  └─────────────┘         │───┘           │
│  │                                               │               │
│  │  ┌─────────┐  ┌───────────────┐  ┌─────────┐│               │
│  │  │ Testing │  │ Documentation │  │ Deploy  ││               │
│  │  └─────────┘  └───────────────┘  └─────────┘│               │
│  └──────────────────────┬───────────────────────┘               │
│                         │                                        │
│                         ▼                                        │
│                  ┌────────────┐                                  │
│                  │ Summarize  │──────► END                       │
│                  └────────────┘                                  │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ Integrations: Jira │ GitHub │ LangSmith │ File System   │    │
│  └─────────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────┘
```

## SDLC Phases

| Phase | Capability |
|-------|-----------|
| **Ideation** | Brainstorming (SCAMPER, Six Hats), competitive analysis, idea scoring |
| **Requirements** | Requirements extraction, user stories, acceptance criteria, Jira sync |
| **Design** | C4 architecture, API contracts (OpenAPI), ERD, Mermaid diagrams, ADRs |
| **Implementation** | Multi-language code generation, project scaffolding, IaC |
| **Code Review** | Security (OWASP), performance, style, quality scoring |
| **Testing** | Unit/integration/E2E tests, test cases, coverage analysis |
| **Documentation** | API docs, technical design, runbooks, changelogs |
| **Deployment** | Deployment plans, rollback procedures, monitoring configs |

See [skills.md](skills.md) for the full capability matrix.

## Quick Start

### Installation

```bash
# Clone the repo
git clone https://github.com/abvijaykumar/SDLC-deep-agents.git
cd SDLC-deep-agents

# Install with pip
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Edit .env with your API keys
```

### Usage

#### Single Task
```bash
# Run a task through the SDLC pipeline
sdlc-agent run "Build a REST API for a todo application with user authentication"

# Run specific phases
sdlc-agent run "Design a microservices architecture for e-commerce" --phases design,documentation

# Auto-sync to Jira
sdlc-agent run "Create user stories for a payment system" --phases requirements --sync-jira

# Use a different model
sdlc-agent run "Review this codebase for security issues" --model claude-opus-4-6

# Save outputs to a specific directory
sdlc-agent run "Generate a full-stack app" --output ./my-project
```

#### Interactive Mode
```bash
sdlc-agent interactive

# With options
sdlc-agent interactive --sync-jira --model claude-sonnet-4-6
```

Interactive commands:
- `/phases` - Show available SDLC phases
- `/status` - Show current session artifacts
- `/save [dir]` - Save artifacts to directory
- `/clear` - Reset session

### Task from File
```bash
# Write your task description to a file
echo "Build a real-time chat application with WebSocket support..." > task.txt
sdlc-agent run task.txt
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `ANTHROPIC_API_KEY` | Anthropic API key | Yes |
| `LANGCHAIN_TRACING_V2` | Enable LangSmith tracing | No |
| `LANGCHAIN_API_KEY` | LangSmith API key | For tracing |
| `LANGCHAIN_PROJECT` | LangSmith project name | For tracing |
| `JIRA_SERVER` | Jira server URL | For Jira sync |
| `JIRA_EMAIL` | Jira account email | For Jira sync |
| `JIRA_API_TOKEN` | Jira API token | For Jira sync |
| `JIRA_PROJECT_KEY` | Jira project key | For Jira sync |
| `GITHUB_TOKEN` | GitHub personal access token | For GitHub integration |
| `GITHUB_REPO` | GitHub repository (org/repo) | For GitHub integration |

### LangSmith Integration

The agent is fully traced with LangSmith for observability:

1. Set `LANGCHAIN_TRACING_V2=true` in `.env`
2. Add your `LANGCHAIN_API_KEY`
3. All agent decisions, token usage, and latencies are tracked
4. View traces at [smith.langchain.com](https://smith.langchain.com)

## Project Structure

```
sdlc_agent/
├── __init__.py
├── main.py                  # CLI entry point (Typer)
├── config.py                # Configuration management
├── state.py                 # LangGraph state definitions
├── graph.py                 # Main LangGraph orchestrator
├── nodes/                   # Phase-specific graph nodes
│   ├── _llm.py              # Shared LLM initialization
│   ├── orchestrator.py      # Task routing & phase selection
│   ├── ideation.py          # Brainstorming & ideation
│   ├── requirements.py      # Requirements & user stories
│   ├── design.py            # Architecture & system design
│   ├── implementation.py    # Code generation
│   ├── code_review.py       # Code review & quality
│   ├── testing.py           # Test generation & validation
│   ├── documentation.py     # Documentation generation
│   ├── deployment.py        # Deployment planning
│   └── summarize.py         # Final output summarization
├── tools/                   # LangChain tools
│   ├── file_tools.py        # File system operations
│   ├── jira_tools.py        # Jira CRUD operations
│   └── architecture_tools.py # Diagram & spec generation
├── integrations/            # External service clients
│   ├── jira_client.py       # Jira bulk operations
│   ├── github_client.py     # GitHub PR/issue management
│   └── langsmith_tracer.py  # LangSmith tracing setup
├── prompts/                 # Prompt templates
│   └── templates.py         # Phase-specific system prompts
└── models/                  # Data models
    └── schemas.py           # Pydantic schemas for all artifacts
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=sdlc_agent

# Lint
ruff check sdlc_agent/

# Type check
mypy sdlc_agent/
```

## How It Works

1. **Task Input**: You describe what you want (e.g., "Build a REST API for task management")
2. **Orchestrator**: The AI analyzes your request and determines which SDLC phases are needed
3. **Phase Execution**: Each phase runs as a specialized LangGraph node with domain-specific prompts and tools
4. **Artifact Generation**: Structured artifacts (requirements, designs, code, tests) are produced at each phase
5. **Context Flow**: Artifacts from earlier phases inform later phases (requirements → design → code → tests)
6. **Integration**: Artifacts can be synced to Jira, GitHub, and tracked in LangSmith
7. **Summary**: A comprehensive summary of all generated artifacts is produced

## License

MIT
