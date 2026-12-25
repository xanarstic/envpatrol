"""AST scanner for environment variable usage in Python source files."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        ".env",
        "env",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "node_modules",
        "dist",
        "build",
        ".tox",
        ".nox",
    }
)

DEFAULT_IGNORE_VARS = frozenset(
    {
        "PATH",
        "HOME",
        "USER",
        "USERNAME",
        "PWD",
        "SHELL",
        "TERM",
        "LANG",
        "LC_ALL",
        "CI",
        "GITHUB_ACTIONS",
        "PYTHONPATH",
        "VIRTUAL_ENV",
        "PYTHONUNBUFFERED",
        "PYTHONDONTWRITEBYTECODE",
        "TMPDIR",
        "TEMP",
        "TMP",
    }
)


@dataclass(frozen=True)
class EnvRef:
    """A single environment variable reference discovered in Python code."""

    name: str
    file: Path
    line: int
    has_default: bool
    source: str  # "os.getenv", "os.environ", "os.environ.get", "pydantic_settings"


def _str_literal(node: ast.AST | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _is_os_environ(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and node.attr == "environ"
        and isinstance(node.value, ast.Name)
        and node.value.id == "os"
    )


def _is_os_getenv(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and node.attr == "getenv"
        and isinstance(node.value, ast.Name)
        and node.value.id == "os"
    )


def _extract_env_prefix(class_node: ast.ClassDef) -> str:
    """Extract env_prefix from Pydantic v2 model_config or v1 Config inner class."""
    for stmt in class_node.body:
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id == "model_config"
                    and isinstance(stmt.value, ast.Call)
                ):
                    for kw in stmt.value.keywords:
                        if kw.arg == "env_prefix":
                            val = _str_literal(kw.value)
                            if val is not None:
                                return val
                if (
                    isinstance(target, ast.Name)
                    and target.id == "model_config"
                    and isinstance(stmt.value, ast.Dict)
                ):
                    for k, v in zip(stmt.value.keys, stmt.value.values, strict=True):
                        if _str_literal(k) == "env_prefix":
                            val = _str_literal(v)
                            if val is not None:
                                return val
        elif isinstance(stmt, ast.ClassDef) and stmt.name == "Config":
            for inner in stmt.body:
                if isinstance(inner, ast.Assign):
                    for target in inner.targets:
                        if isinstance(target, ast.Name) and target.id == "env_prefix":
                            val = _str_literal(inner.value)
                            if val is not None:
                                return val
    return ""


def _is_base_settings(class_node: ast.ClassDef) -> bool:
    for base in class_node.bases:
        if isinstance(base, ast.Name) and base.id == "BaseSettings":
            return True
        if isinstance(base, ast.Attribute) and base.attr == "BaseSettings":
            return True
    return False


def _field_alias(value_node: ast.AST | None) -> str | None:
    if not isinstance(value_node, ast.Call):
        return None
    if isinstance(value_node.func, ast.Name) and value_node.func.id == "Field":
        for kw in value_node.keywords:
            if kw.arg in ("validation_alias", "alias", "env"):
                alias = _str_literal(kw.value)
                if alias:
                    return alias
    return None


def scan_file(path: Path) -> list[EnvRef]:
    """Scan a single Python file for environment variable references."""
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return []

    refs: list[EnvRef] = []

    for node in ast.walk(tree):
        # os.getenv("KEY", default=...)
        if isinstance(node, ast.Call) and _is_os_getenv(node.func):
            if node.args:
                key = _str_literal(node.args[0])
                if key:
                    has_default = len(node.args) > 1 or any(
                        kw.arg == "default" for kw in node.keywords
                    )
                    refs.append(EnvRef(key, path, node.lineno, has_default, "os.getenv"))

        # os.environ.get("KEY", default=...)
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "get"
            and _is_os_environ(node.func.value)
        ):
            if node.args:
                key = _str_literal(node.args[0])
                if key:
                    has_default = len(node.args) > 1 or any(
                        kw.arg == "default" for kw in node.keywords
                    )
                    refs.append(EnvRef(key, path, node.lineno, has_default, "os.environ.get"))

        # os.environ["KEY"] (ignore writes like os.environ["KEY"] = "val")
        elif (
            isinstance(node, ast.Subscript)
            and _is_os_environ(node.value)
            and isinstance(node.ctx, ast.Load)
        ):
            key = _str_literal(node.slice)
            if key:
                refs.append(EnvRef(key, path, node.lineno, False, "os.environ"))

        # class Settings(BaseSettings): ...
        elif isinstance(node, ast.ClassDef) and _is_base_settings(node):
            prefix = _extract_env_prefix(node)
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                    field_name = stmt.target.id
                    if field_name.startswith("_") or field_name == "model_config":
                        continue
                    alias = _field_alias(stmt.value)
                    env_name = alias if alias else f"{prefix}{field_name}".upper()
                    has_default = stmt.value is not None and not (
                        isinstance(stmt.value, ast.Call)
                        and isinstance(stmt.value.func, ast.Name)
                        and stmt.value.func.id == "Field"
                        and not stmt.value.args
                        and not any(
                            kw.arg in ("default", "default_factory") for kw in stmt.value.keywords
                        )
                    )
                    refs.append(
                        EnvRef(env_name, path, stmt.lineno, has_default, "pydantic_settings")
                    )

    return refs


def scan_directory(root: Path) -> list[EnvRef]:
    """Recursively scan all Python files under *root*, skipping virtualenvs and caches."""
    refs: list[EnvRef] = []
    for path in sorted(root.rglob("*.py")):
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        refs.extend(scan_file(path))
    return refs
