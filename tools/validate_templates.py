#!/usr/bin/env python3
"""Static checks for Azure DevOps YAML pipelines.

Azure DevOps only reports a broken template reference when a pipeline is queued.
This script catches those problems in CI, before merge:

* every `template:` reference resolves to a file that exists
* every parameter passed to a template is declared by that template
* every required parameter (no default) is passed
"""
from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml


def iter_template_calls(node: Any) -> Iterator[tuple[str, dict]]:
    """Yield (template_path, parameters) for every template call in a YAML tree."""
    if isinstance(node, dict):
        ref = node.get("template")
        if isinstance(ref, str) and "${{" not in ref:
            yield ref, node.get("parameters") or {}
        for key, value in node.items():
            if key != "parameters" or not isinstance(value, list):
                yield from iter_template_calls(value)
    elif isinstance(node, list):
        for item in node:
            yield from iter_template_calls(item)


def declared_parameters(doc: Any) -> dict[str, bool]:
    """Return {name: has_default} for a template's declared parameters."""
    params = doc.get("parameters") if isinstance(doc, dict) else None
    if not isinstance(params, list):
        return {}
    return {p["name"]: "default" in p for p in params if isinstance(p, dict) and "name" in p}


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    for path in sorted(root.rglob("*.yml")):
        doc = yaml.safe_load(path.read_text())
        for ref, passed in iter_template_calls(doc):
            target = (path.parent / ref).resolve()
            where = f"{path.relative_to(root)} -> {ref}"
            if not target.is_file():
                errors.append(f"{where}: template file not found")
                continue
            target_doc = yaml.safe_load(target.read_text())
            declared = declared_parameters(target_doc)
            if not declared:
                continue  # variable templates take no parameters
            for name in passed:
                if name not in declared:
                    errors.append(f"{where}: passes undeclared parameter '{name}'")
            for name, has_default in declared.items():
                if not has_default and name not in passed:
                    errors.append(f"{where}: missing required parameter '{name}'")
    return errors


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "pipelines")
    errors = validate(root)
    for err in errors:
        print(f"ERROR {err}")
    print(f"Checked templates under {root}: {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
