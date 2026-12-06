"""n8n workflow JSON schema validator and CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


def validate_n8n_template(data: Dict[str, Any]) -> List[str]:
    """Validate basic structural integrity of an importable n8n workflow JSON."""
    errors: List[str] = []
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        errors.append("Missing non-empty workflow 'name'.")
    nodes = data.get("nodes")
    if not isinstance(nodes, list) or len(nodes) == 0:
        errors.append("Workflow must contain a non-empty 'nodes' list.")
        return errors

    node_names = set()
    for idx, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"Node at index {idx} must be an object.")
            continue
        for req in ("id", "name", "type", "position"):
            if req not in node:
                errors.append(f"Node at index {idx} missing required field '{req}'.")
        if isinstance(node.get("name"), str):
            node_names.add(node["name"])

    connections = data.get("connections")
    if not isinstance(connections, dict):
        errors.append("Workflow must contain a 'connections' object.")
    else:
        for src, outputs in connections.items():
            if src not in node_names:
                errors.append(f"Connection source '{src}' does not match any node name.")
            if isinstance(outputs, dict):
                for branches in outputs.values():
                    for branch in branches:
                        for edge in branch:
                            target = edge.get("node")
                            if target and target not in node_names:
                                errors.append(f"Connection target '{target}' does not match any node name.")
    return errors


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate n8n workflow JSON templates")
    parser.add_argument("paths", nargs="+", help="Paths to n8n workflow JSON files or directories")
    args = parser.parse_args(argv)

    files: List[Path] = []
    for raw in args.paths:
        p = Path(raw)
        if p.is_dir():
            files.extend(sorted(p.glob("*.json")))
        else:
            files.append(p)

    has_errors = False
    report = []
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        errs = validate_n8n_template(data)
        if errs:
            has_errors = True
        report.append({"file": str(f), "valid": len(errs) == 0, "errors": errs})

    print(json.dumps({"results": report}, indent=2))
    return 1 if has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
