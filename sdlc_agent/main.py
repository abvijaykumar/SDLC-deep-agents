"""CLI entry point for the SDLC Deep Agent."""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from typing import Optional

import structlog
import typer
from langchain_core.messages import HumanMessage
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from sdlc_agent.config import get_settings
from sdlc_agent.graph import build_sdlc_graph
from sdlc_agent.integrations.langsmith_tracer import configure_langsmith
from sdlc_agent.models.schemas import SDLCPhase

logger = structlog.get_logger()
console = Console()
app = typer.Typer(
    name="sdlc-agent",
    help="SDLC Deep Agent - Full software development lifecycle automation",
    no_args_is_help=True,
)


# ---------------------------------------------------------------------------
# Run command - the main entry point
# ---------------------------------------------------------------------------


@app.command()
def run(
    task: str = typer.Argument(..., help="Task description or path to a file containing the task"),
    phases: Optional[str] = typer.Option(
        None,
        "--phases",
        "-p",
        help="Comma-separated list of phases to run (e.g., 'requirements,design,implementation')",
    ),
    model: str = typer.Option(
        None,
        "--model",
        "-m",
        help="Override the LLM model to use",
    ),
    sync_jira: bool = typer.Option(
        False,
        "--sync-jira",
        help="Automatically sync user stories to Jira",
    ),
    output_dir: str = typer.Option(
        "./output",
        "--output",
        "-o",
        help="Output directory for generated artifacts",
    ),
    max_iterations: int = typer.Option(
        50,
        "--max-iterations",
        help="Maximum number of graph iterations",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Enable verbose logging",
    ),
):
    """Run the SDLC Deep Agent with a given task."""
    # Configure logging
    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(
            structlog.logging.DEBUG if verbose else structlog.logging.INFO
        ),
    )

    # Configure LangSmith
    configure_langsmith()

    # Read task from file if path is provided
    task_path = Path(task)
    if task_path.exists() and task_path.is_file():
        task_text = task_path.read_text(encoding="utf-8")
        console.print(f"[dim]Loaded task from: {task_path}[/dim]")
    else:
        task_text = task

    console.print(Panel(task_text, title="SDLC Deep Agent - Task", border_style="cyan"))

    # Build configuration
    configurable = {}
    if model:
        configurable["model"] = model

    context = {"auto_sync_jira": sync_jira}

    # Parse phase filters
    if phases:
        phase_list = [p.strip() for p in phases.split(",")]
        context["phase_filter"] = phase_list
        console.print(f"[dim]Running phases: {', '.join(phase_list)}[/dim]")

    # Run the graph
    asyncio.run(
        _run_graph(
            task=task_text,
            configurable=configurable,
            context=context,
            output_dir=output_dir,
            max_iterations=max_iterations,
        )
    )


async def _run_graph(
    task: str,
    configurable: dict,
    context: dict,
    output_dir: str,
    max_iterations: int,
) -> None:
    """Execute the SDLC graph asynchronously."""
    graph = build_sdlc_graph()
    thread_id = str(uuid.uuid4())

    initial_state = {
        "messages": [HumanMessage(content=task)],
        "task_description": task,
        "max_iterations": max_iterations,
        "context": context,
    }

    config = {
        "configurable": {
            "thread_id": thread_id,
            **configurable,
        },
    }

    console.print("\n[bold cyan]Running SDLC pipeline...[/bold cyan]\n")

    final_state = None
    async for event in graph.astream(initial_state, config=config, stream_mode="updates"):
        for node_name, update in event.items():
            _print_node_update(node_name, update)
            final_state = update

    console.print("\n[bold green]Pipeline complete![/bold green]\n")

    # Save outputs
    if final_state:
        await _save_outputs(graph, thread_id, config, output_dir)


def _print_node_update(node_name: str, update: dict) -> None:
    """Print a formatted update for a graph node execution."""
    phase_icons = {
        "orchestrator": "compass",
        "ideation": "bulb",
        "requirements": "memo",
        "design": "triangular_ruler",
        "implementation": "hammer_and_wrench",
        "code_review": "mag",
        "testing": "test_tube",
        "documentation": "books",
        "deployment": "rocket",
        "jira_sync": "link",
        "summarize": "sparkles",
    }

    icon = phase_icons.get(node_name, "gear")
    console.print(f"\n[bold blue][{node_name}][/bold blue]")

    # Print messages from the update
    messages = update.get("messages", [])
    for msg in messages:
        content = msg.content if hasattr(msg, "content") else str(msg)
        if len(content) > 500:
            content = content[:500] + "..."
        console.print(f"  {content}")


async def _save_outputs(graph, thread_id: str, config: dict, output_dir: str) -> None:
    """Save generated artifacts to the output directory."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Get final state from checkpoint
    state = await graph.aget_state(config)
    if not state or not state.values:
        return

    values = state.values
    saved_files = []

    # Save generated code
    for gc in values.get("generated_code", []):
        file_path = output_path / gc.file_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(gc.content, encoding="utf-8")
        saved_files.append(str(file_path))

    # Save generated tests
    for gt in values.get("generated_tests", []):
        file_path = output_path / gt.file_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(gt.content, encoding="utf-8")
        saved_files.append(str(file_path))

    # Save documentation
    for doc in values.get("documentation", []):
        filename = doc.title.lower().replace(" ", "_") + ".md"
        file_path = output_path / "docs" / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(doc.content, encoding="utf-8")
        saved_files.append(str(file_path))

    # Save requirements as JSON
    if values.get("requirements"):
        req_path = output_path / "requirements.json"
        req_path.write_text(
            json.dumps(values["requirements"].model_dump(), indent=2, default=str),
            encoding="utf-8",
        )
        saved_files.append(str(req_path))

    # Save architecture as JSON
    if values.get("architecture"):
        arch_path = output_path / "architecture.json"
        arch_path.write_text(
            json.dumps(values["architecture"].model_dump(), indent=2),
            encoding="utf-8",
        )
        saved_files.append(str(arch_path))

    # Save code review report
    if values.get("code_review"):
        review_path = output_path / "code_review.json"
        review_path.write_text(
            json.dumps(values["code_review"].model_dump(), indent=2),
            encoding="utf-8",
        )
        saved_files.append(str(review_path))

    # Save quality report
    if values.get("quality_report"):
        quality_path = output_path / "quality_report.json"
        quality_path.write_text(
            json.dumps(values["quality_report"].model_dump(), indent=2),
            encoding="utf-8",
        )
        saved_files.append(str(quality_path))

    if saved_files:
        console.print(Panel(
            "\n".join(f"  {f}" for f in saved_files),
            title=f"Saved {len(saved_files)} artifacts to {output_dir}",
            border_style="green",
        ))


# ---------------------------------------------------------------------------
# Interactive mode
# ---------------------------------------------------------------------------


@app.command()
def interactive(
    model: str = typer.Option(None, "--model", "-m", help="Override the LLM model"),
    sync_jira: bool = typer.Option(False, "--sync-jira", help="Auto-sync to Jira"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose logging"),
):
    """Run the SDLC Deep Agent in interactive mode."""
    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(
            structlog.logging.DEBUG if verbose else structlog.logging.INFO
        ),
    )
    configure_langsmith()

    console.print(
        Panel(
            "[bold]SDLC Deep Agent - Interactive Mode[/bold]\n\n"
            "Describe your task and the agent will route it through the appropriate\n"
            "SDLC phases. Type 'quit' or 'exit' to stop.\n\n"
            "Commands:\n"
            "  /phases        - Show available SDLC phases\n"
            "  /status        - Show current artifacts\n"
            "  /sync-jira     - Sync stories to Jira\n"
            "  /save [dir]    - Save artifacts to directory\n"
            "  /clear         - Reset session",
            border_style="cyan",
        )
    )

    asyncio.run(
        _interactive_loop(
            model=model,
            sync_jira=sync_jira,
        )
    )


async def _interactive_loop(model: str | None, sync_jira: bool) -> None:
    """Run the interactive REPL loop."""
    graph = build_sdlc_graph()
    thread_id = str(uuid.uuid4())
    config = {
        "configurable": {
            "thread_id": thread_id,
            **({"model": model} if model else {}),
        },
    }

    while True:
        try:
            user_input = console.input("\n[bold cyan]sdlc>[/bold cyan] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye![/dim]")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit"):
            console.print("[dim]Goodbye![/dim]")
            break

        # Handle commands
        if user_input.startswith("/"):
            await _handle_command(user_input, graph, config)
            continue

        # Run through graph
        state_input = {
            "messages": [HumanMessage(content=user_input)],
            "task_description": user_input,
            "context": {"auto_sync_jira": sync_jira},
        }

        console.print("\n[dim]Processing...[/dim]")

        async for event in graph.astream(state_input, config=config, stream_mode="updates"):
            for node_name, update in event.items():
                _print_node_update(node_name, update)


async def _handle_command(command: str, graph, config: dict) -> None:
    """Handle interactive commands."""
    cmd = command.lower().split()

    if cmd[0] == "/phases":
        table = Table(title="SDLC Phases")
        table.add_column("Phase", style="cyan")
        table.add_column("Description")
        for phase in SDLCPhase:
            table.add_row(phase.value, _phase_description(phase))
        console.print(table)

    elif cmd[0] == "/status":
        state = await graph.aget_state(config)
        if state and state.values:
            _print_status(state.values)
        else:
            console.print("[dim]No artifacts yet.[/dim]")

    elif cmd[0] == "/save":
        output_dir = cmd[1] if len(cmd) > 1 else "./output"
        await _save_outputs(graph, config["configurable"]["thread_id"], config, output_dir)

    elif cmd[0] == "/clear":
        config["configurable"]["thread_id"] = str(uuid.uuid4())
        console.print("[dim]Session reset.[/dim]")

    else:
        console.print(f"[dim]Unknown command: {cmd[0]}[/dim]")


def _phase_description(phase: SDLCPhase) -> str:
    """Return a short description for each phase."""
    descriptions = {
        SDLCPhase.IDEATION: "Brainstorming, idea generation, competitive analysis",
        SDLCPhase.REQUIREMENTS: "Requirements analysis, user stories, acceptance criteria",
        SDLCPhase.DESIGN: "System architecture, API design, database schemas",
        SDLCPhase.IMPLEMENTATION: "Code generation, scaffolding, infrastructure as code",
        SDLCPhase.CODE_REVIEW: "Code review, security analysis, quality checks",
        SDLCPhase.TESTING: "Test generation, test cases, quality validation",
        SDLCPhase.DOCUMENTATION: "API docs, technical docs, ADRs, runbooks",
        SDLCPhase.DEPLOYMENT: "Deployment planning, rollback procedures, monitoring",
    }
    return descriptions.get(phase, "")


def _print_status(values: dict) -> None:
    """Print current session status."""
    table = Table(title="Session Artifacts")
    table.add_column("Artifact", style="cyan")
    table.add_column("Status")

    artifacts = [
        ("Brainstorm", values.get("brainstorm")),
        ("Requirements", values.get("requirements")),
        ("Architecture", values.get("architecture")),
        ("Generated Code", values.get("generated_code")),
        ("Code Review", values.get("code_review")),
        ("Test Cases", values.get("test_cases")),
        ("Generated Tests", values.get("generated_tests")),
        ("Quality Report", values.get("quality_report")),
        ("Documentation", values.get("documentation")),
        ("Jira Sync", values.get("jira_sync")),
    ]

    for name, value in artifacts:
        if value is None:
            status = "[dim]Not generated[/dim]"
        elif isinstance(value, list):
            status = f"[green]{len(value)} items[/green]"
        else:
            status = "[green]Generated[/green]"
        table.add_row(name, status)

    console.print(table)


if __name__ == "__main__":
    app()
