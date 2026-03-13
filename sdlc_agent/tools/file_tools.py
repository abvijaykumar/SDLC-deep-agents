"""File system tools for reading, writing, and searching code."""

from __future__ import annotations

import os
from pathlib import Path

from langchain_core.tools import tool


@tool
def read_file(file_path: str) -> str:
    """Read the contents of a file.

    Args:
        file_path: Path to the file to read.
    """
    path = Path(file_path)
    if not path.exists():
        return f"Error: File not found: {file_path}"
    if not path.is_file():
        return f"Error: Not a file: {file_path}"
    try:
        return path.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading file: {e}"


@tool
def write_file(file_path: str, content: str) -> str:
    """Write content to a file, creating directories as needed.

    Args:
        file_path: Path to the file to write.
        content: Content to write to the file.
    """
    path = Path(file_path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return f"Successfully wrote {len(content)} characters to {file_path}"
    except Exception as e:
        return f"Error writing file: {e}"


@tool
def list_directory(directory: str, pattern: str = "*") -> str:
    """List files in a directory matching a glob pattern.

    Args:
        directory: Directory path to list.
        pattern: Glob pattern to filter files (default: '*').
    """
    path = Path(directory)
    if not path.exists():
        return f"Error: Directory not found: {directory}"
    if not path.is_dir():
        return f"Error: Not a directory: {directory}"
    try:
        files = sorted(path.glob(pattern))
        if not files:
            return f"No files matching '{pattern}' in {directory}"
        return "\n".join(str(f.relative_to(path)) for f in files[:200])
    except Exception as e:
        return f"Error listing directory: {e}"


@tool
def search_files(directory: str, pattern: str, file_glob: str = "**/*") -> str:
    """Search for a text pattern across files in a directory.

    Args:
        directory: Root directory to search.
        pattern: Text pattern to search for (case-insensitive).
        file_glob: Glob pattern to filter which files to search (default: '**/*').
    """
    path = Path(directory)
    if not path.exists():
        return f"Error: Directory not found: {directory}"

    results = []
    pattern_lower = pattern.lower()
    try:
        for file_path in path.glob(file_glob):
            if not file_path.is_file():
                continue
            try:
                content = file_path.read_text(encoding="utf-8")
                for i, line in enumerate(content.splitlines(), 1):
                    if pattern_lower in line.lower():
                        rel = file_path.relative_to(path)
                        results.append(f"{rel}:{i}: {line.strip()}")
                        if len(results) >= 100:
                            results.append("... (truncated at 100 results)")
                            return "\n".join(results)
            except (UnicodeDecodeError, PermissionError):
                continue
        if not results:
            return f"No matches for '{pattern}' in {directory}"
        return "\n".join(results)
    except Exception as e:
        return f"Error searching files: {e}"


FILE_TOOLS = [read_file, write_file, list_directory, search_files]
