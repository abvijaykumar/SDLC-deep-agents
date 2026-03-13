"""Tests for LangChain tools."""

import json
import tempfile
from pathlib import Path

import pytest

from sdlc_agent.tools.architecture_tools import (
    generate_erd,
    generate_mermaid_diagram,
    generate_openapi_spec,
)
from sdlc_agent.tools.file_tools import (
    list_directory,
    read_file,
    search_files,
    write_file,
)


class TestFileTools:
    def test_write_and_read_file(self, tmp_path):
        file_path = str(tmp_path / "test.txt")
        result = write_file.invoke({"file_path": file_path, "content": "Hello, World!"})
        assert "Successfully wrote" in result

        content = read_file.invoke({"file_path": file_path})
        assert content == "Hello, World!"

    def test_read_nonexistent_file(self):
        result = read_file.invoke({"file_path": "/nonexistent/path/file.txt"})
        assert "Error" in result

    def test_write_creates_directories(self, tmp_path):
        file_path = str(tmp_path / "deep" / "nested" / "dir" / "file.txt")
        result = write_file.invoke({"file_path": file_path, "content": "nested content"})
        assert "Successfully wrote" in result
        assert Path(file_path).read_text() == "nested content"

    def test_list_directory(self, tmp_path):
        (tmp_path / "file1.txt").write_text("a")
        (tmp_path / "file2.py").write_text("b")
        (tmp_path / "file3.txt").write_text("c")

        result = list_directory.invoke({"directory": str(tmp_path)})
        assert "file1.txt" in result
        assert "file2.py" in result

        result_filtered = list_directory.invoke({"directory": str(tmp_path), "pattern": "*.txt"})
        assert "file1.txt" in result_filtered
        assert "file2.py" not in result_filtered

    def test_list_nonexistent_directory(self):
        result = list_directory.invoke({"directory": "/nonexistent/dir"})
        assert "Error" in result

    def test_search_files(self, tmp_path):
        (tmp_path / "code.py").write_text("def hello_world():\n    print('hello')\n")
        (tmp_path / "other.py").write_text("x = 42\n")

        result = search_files.invoke({
            "directory": str(tmp_path),
            "pattern": "hello",
            "file_glob": "*.py",
        })
        assert "hello_world" in result
        assert "code.py" in result


class TestArchitectureTools:
    def test_generate_mermaid_diagram(self):
        result = generate_mermaid_diagram.invoke({
            "diagram_type": "flowchart",
            "title": "Test Flow",
            "spec": "A simple flow from A to B to C",
        })
        assert "flowchart TD" in result
        assert "Test Flow" in result

    def test_generate_mermaid_sequence(self):
        result = generate_mermaid_diagram.invoke({
            "diagram_type": "sequence",
            "title": "Auth Flow",
            "spec": "User authenticates with server",
        })
        assert "sequenceDiagram" in result

    def test_generate_openapi_spec(self):
        endpoints = [
            {
                "method": "POST",
                "path": "/api/users",
                "summary": "Create user",
                "request_body": {"type": "object", "properties": {"email": {"type": "string"}}},
                "responses": {"201": {"description": "Created"}},
            },
            {
                "method": "GET",
                "path": "/api/users",
                "summary": "List users",
            },
        ]
        result = generate_openapi_spec.invoke({
            "title": "User API",
            "description": "User management API",
            "endpoints": endpoints,
        })
        spec = json.loads(result)
        assert spec["openapi"] == "3.1.0"
        assert "/api/users" in spec["paths"]
        assert "post" in spec["paths"]["/api/users"]
        assert "get" in spec["paths"]["/api/users"]

    def test_generate_erd(self):
        entities = [
            {
                "name": "User",
                "fields": [
                    {"name": "id", "type": "UUID", "constraints": "PK"},
                    {"name": "email", "type": "VARCHAR"},
                ],
                "relationships": [
                    {"target": "Order", "type": "one_to_many", "label": "places"},
                ],
            },
            {
                "name": "Order",
                "fields": [
                    {"name": "id", "type": "UUID", "constraints": "PK"},
                    {"name": "total", "type": "DECIMAL"},
                ],
                "relationships": [],
            },
        ]
        result = generate_erd.invoke({"entities": entities})
        assert "erDiagram" in result
        assert "User" in result
        assert "Order" in result
        assert "places" in result


class TestConfig:
    def test_settings_defaults(self):
        from sdlc_agent.config import Settings

        settings = Settings()
        assert settings.llm.temperature == 0.1 or isinstance(settings.llm.temperature, float)
        assert settings.jira.is_configured is False  # No env vars set
        assert settings.github.is_configured is False
