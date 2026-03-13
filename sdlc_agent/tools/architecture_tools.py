"""Architecture and diagram generation tools."""

from __future__ import annotations

from langchain_core.tools import tool


@tool
def generate_mermaid_diagram(diagram_type: str, title: str, spec: str) -> str:
    """Generate a Mermaid diagram from a specification.

    Args:
        diagram_type: Type of diagram (flowchart, sequence, class, er, c4, stateDiagram).
        title: Title for the diagram.
        spec: Natural language description of what the diagram should contain.
    """
    # This tool's actual diagram content is produced by the LLM using the spec.
    # The tool provides the Mermaid boilerplate wrapper.
    type_prefixes = {
        "flowchart": "flowchart TD",
        "sequence": "sequenceDiagram",
        "class": "classDiagram",
        "er": "erDiagram",
        "c4_context": "C4Context",
        "c4_container": "C4Container",
        "c4_component": "C4Component",
        "stateDiagram": "stateDiagram-v2",
        "gantt": "gantt",
    }
    prefix = type_prefixes.get(diagram_type, "flowchart TD")
    return (
        f"---\ntitle: {title}\n---\n"
        f"{prefix}\n"
        f"    %% Specification: {spec}\n"
        f"    %% Generate the full Mermaid diagram content based on the specification above."
    )


@tool
def generate_openapi_spec(
    title: str,
    description: str,
    endpoints: list[dict],
    version: str = "1.0.0",
) -> str:
    """Generate an OpenAPI 3.1 specification from endpoint definitions.

    Args:
        title: API title.
        description: API description.
        endpoints: List of endpoint dicts with keys: method, path, summary, request_body, responses.
        version: API version.
    """
    import json

    paths: dict = {}
    for ep in endpoints:
        path = ep.get("path", "/")
        method = ep.get("method", "get").lower()
        operation: dict = {
            "summary": ep.get("summary", ""),
            "responses": ep.get("responses", {"200": {"description": "Success"}}),
        }
        if ep.get("request_body"):
            operation["requestBody"] = {
                "content": {
                    "application/json": {
                        "schema": ep["request_body"],
                    }
                }
            }
        paths.setdefault(path, {})[method] = operation

    spec = {
        "openapi": "3.1.0",
        "info": {"title": title, "description": description, "version": version},
        "paths": paths,
    }
    return json.dumps(spec, indent=2)


@tool
def generate_erd(entities: list[dict]) -> str:
    """Generate a Mermaid ER diagram from entity definitions.

    Args:
        entities: List of entity dicts with keys: name, fields (list of {name, type, constraints}), relationships (list of {target, type, label}).
    """
    lines = ["erDiagram"]
    for entity in entities:
        name = entity.get("name", "Entity")
        lines.append(f"    {name} {{")
        for field in entity.get("fields", []):
            constraint = field.get("constraints", "")
            lines.append(f"        {field['type']} {field['name']} {constraint}".rstrip())
        lines.append("    }")

    for entity in entities:
        name = entity.get("name", "Entity")
        for rel in entity.get("relationships", []):
            rel_type_map = {
                "one_to_one": "||--||",
                "one_to_many": "||--o{",
                "many_to_one": "}o--||",
                "many_to_many": "}o--o{",
            }
            rel_symbol = rel_type_map.get(rel.get("type", ""), "||--o{")
            lines.append(f'    {name} {rel_symbol} {rel["target"]} : "{rel.get("label", "")}"')

    return "\n".join(lines)


ARCHITECTURE_TOOLS = [generate_mermaid_diagram, generate_openapi_spec, generate_erd]
