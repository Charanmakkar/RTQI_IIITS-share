"""Python 3.6.9 compatibility AST + static scan across ALL edge/**/*.py files."""

import ast
from pathlib import Path
import re

import pytest

EDGE_DIR = Path(__file__).resolve().parent.parent.parent / "edge"
EDGE_PY_FILES = sorted(EDGE_DIR.rglob("*.py"))

PEP585_BUILTINS = {"list", "dict", "tuple", "set", "frozenset", "type"}


def _iter_annotation_nodes(tree):
    """Yield all AST nodes that appear inside type annotations."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.returns is not None:
                yield node.returns
            for arg in list(node.args.args) + list(node.args.kwonlyargs):
                if arg.annotation is not None:
                    yield arg.annotation
            if node.args.vararg and node.args.vararg.annotation is not None:
                yield node.args.vararg.annotation
            if node.args.kwarg and node.args.kwarg.annotation is not None:
                yield node.args.kwarg.annotation
        elif isinstance(node, ast.AnnAssign) and node.annotation is not None:
            yield node.annotation


@pytest.mark.parametrize(
    "py_file",
    EDGE_PY_FILES,
    ids=[str(p.relative_to(EDGE_DIR)) for p in EDGE_PY_FILES],
)
def test_edge_file_is_python36_compatible(py_file):
    assert EDGE_PY_FILES, "Expected edge/**/*.py files to exist"
    source = py_file.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(py_file))
    violations = []

    for node in ast.walk(tree):
        # 1. from __future__ import annotations (Python 3.7+)
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            for alias in node.names:
                if alias.name == "annotations":
                    violations.append(f"L{node.lineno}: forbidden 'from __future__ import annotations'")

        # 2. dataclasses import (Python 3.7+)
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "dataclasses" or alias.name.startswith("dataclasses."):
                    violations.append(f"L{node.lineno}: forbidden 'import dataclasses'")
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module == "dataclasses" or node.module.startswith("dataclasses."):
                violations.append(f"L{node.lineno}: forbidden 'from dataclasses import ...'")

        # 3. Walrus operator := (Python 3.8+)
        if hasattr(ast, "NamedExpr") and isinstance(node, ast.NamedExpr):
            violations.append(f"L{node.lineno}: forbidden walrus operator ':='")

        # 4. match / case (Python 3.10+)
        if hasattr(ast, "Match") and isinstance(node, ast.Match):
            violations.append(f"L{node.lineno}: forbidden 'match/case' syntax")

        # 5. Positional-only '/' syntax (Python 3.8+)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if getattr(node.args, "posonlyargs", []):
                violations.append(f"L{node.lineno}: forbidden positional-only '/' arguments")

        # 6. Banned Python 3.7+ stdlib attributes/calls
        if isinstance(node, ast.Attribute):
            if node.attr == "monotonic_ns":
                violations.append(f"L{node.lineno}: forbidden 'time.monotonic_ns' (use monotonic() * 1e9)")
            if node.attr == "fromisoformat":
                violations.append(f"L{node.lineno}: forbidden '.fromisoformat()' (Python 3.7+)")
            if (
                node.attr == "run"
                and isinstance(node.value, ast.Name)
                and node.value.id == "asyncio"
            ):
                violations.append(f"L{node.lineno}: forbidden 'asyncio.run()'")

        # 7. subprocess.run(..., capture_output=..., text=...) (Python 3.7+)
        if isinstance(node, ast.Call):
            func = node.func
            if (
                isinstance(func, ast.Attribute)
                and func.attr == "run"
                and isinstance(func.value, ast.Name)
                and func.value.id == "subprocess"
            ):
                for kw in node.keywords:
                    if kw.arg in ("capture_output", "text"):
                        violations.append(
                            f"L{node.lineno}: forbidden subprocess.run(..., {kw.arg}=...) in Python 3.6"
                        )

    # 8. PEP 585 (list[int], dict[str, int]) and PEP 604 (X | Y) inside annotations
    for ann_root in _iter_annotation_nodes(tree):
        for sub in ast.walk(ann_root):
            if isinstance(sub, ast.Subscript) and isinstance(sub.value, ast.Name):
                if sub.value.id in PEP585_BUILTINS:
                    violations.append(
                        f"L{sub.lineno}: forbidden PEP 585 annotation '{sub.value.id}[...]'"
                    )
            if isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.BitOr):
                violations.append(f"L{sub.lineno}: forbidden PEP 604 union annotation 'X | Y'")

    # 9. Regex belt-and-suspenders scan for banned APIs in code lines (ignoring comments)
    code_only_lines = [
        line.split("#", 1)[0] for line in source.splitlines()
    ]
    code_only = "\n".join(code_only_lines)
    for pattern, label in (
        (r"\btime\.monotonic_ns\b", "time.monotonic_ns"),
        (r"\bdatetime\.fromisoformat\b", "datetime.fromisoformat"),
        (r"\basyncio\.run\b", "asyncio.run"),
        (r"from\s+__future__\s+import\s+annotations", "from __future__ import annotations"),
    ):
        if re.search(pattern, code_only):
            violations.append(f"Regex matched banned Python 3.7+ API: {label}")

    assert not violations, f"Python 3.6.9 compatibility violations in {py_file}:\n" + "\n".join(violations)
