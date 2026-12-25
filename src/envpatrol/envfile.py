"""Parse and update .env / .env.example files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_KEY_LINE_RE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$")
DEFAULT_ENV_CANDIDATES = (".env.example", ".env.template", ".env.sample", ".env")


@dataclass(frozen=True)
class EnvFileData:
    """Parsed entries and duplicate keys from an env file."""

    path: Path
    keys: dict[str, int]  # key -> 1-based line number of first occurrence
    duplicates: dict[str, list[int]]  # key -> all 1-based line numbers


def find_env_file(root: Path, explicit: str | None = None) -> Path | None:
    """Return the explicit env file or the first matching default candidate under *root*."""
    if explicit:
        p = Path(explicit)
        return p if p.is_absolute() else root / p
    for name in DEFAULT_ENV_CANDIDATES:
        candidate = root / name
        if candidate.is_file():
            return candidate
    return None


def parse_env_file(path: Path) -> EnvFileData:
    """Parse key names and line numbers from a dotenv-style file."""
    keys: dict[str, int] = {}
    seen_lines: dict[str, list[int]] = {}
    text = path.read_text(encoding="utf-8")
    for lineno, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _KEY_LINE_RE.match(raw)
        if not match:
            continue
        key = match.group(1)
        seen_lines.setdefault(key, []).append(lineno)
        if key not in keys:
            keys[key] = lineno
    duplicates = {k: lines for k, lines in seen_lines.items() if len(lines) > 1}
    return EnvFileData(path=path, keys=keys, duplicates=duplicates)


def append_missing_keys(path: Path, missing_keys: list[str]) -> list[str]:
    """Append missing keys to *path* while preserving existing contents and comments."""
    if not missing_keys:
        return []
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    lines = [f"{k}=" for k in sorted(set(missing_keys))]
    prefix = ""
    if existing and not existing.endswith("\n"):
        prefix = "\n"
    header = "\n# Added by envpatrol\n" if existing.strip() else "# Added by envpatrol\n"
    addition = f"{prefix}{header}" + "\n".join(lines) + "\n"
    path.write_text(existing + addition, encoding="utf-8")
    return sorted(set(missing_keys))
