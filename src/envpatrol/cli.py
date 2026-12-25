"""Command-line interface for envpatrol."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .envfile import append_missing_keys, find_env_file, parse_env_file
from .scanner import DEFAULT_IGNORE_VARS, EnvRef, scan_directory


def _parse_ignore(values: list[str] | None) -> set[str]:
    ignored = set(DEFAULT_IGNORE_VARS)
    for item in values or []:
        for part in item.split(","):
            name = part.strip()
            if name:
                ignored.add(name)
    return ignored


def _rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def run_check(
    root: Path,
    env_file: str | None = None,
    strict: bool = False,
    fix: bool = False,
    as_json: bool = False,
    ignore: list[str] | None = None,
) -> int:
    """Run envpatrol check and return exit code (0 = clean, 1 = issues found, 2 = error)."""
    target_env = find_env_file(root, env_file)
    if target_env is None or not target_env.is_file():
        msg = (
            f"No env file found under {root}"
            if not env_file
            else f"Env file not found: {target_env}"
        )
        if as_json:
            print(json.dumps({"error": msg}, indent=2))
        else:
            print(f"error: {msg}", file=sys.stderr)
        return 2

    ignored = _parse_ignore(ignore)
    env_data = parse_env_file(target_env)
    all_refs = [r for r in scan_directory(root) if r.name not in ignored]

    by_key: dict[str, list[EnvRef]] = {}
    for ref in all_refs:
        by_key.setdefault(ref.name, []).append(ref)

    missing = sorted(k for k in by_key if k not in env_data.keys)
    unused = sorted(k for k in env_data.keys if k not in by_key and k not in ignored)
    duplicates = env_data.duplicates

    added: list[str] = []
    if fix and missing:
        added = append_missing_keys(target_env, missing)
        missing = []

    has_error = bool(missing) or (strict and (bool(unused) or bool(duplicates)))

    if as_json:
        payload = {
            "env_file": _rel(target_env, root),
            "missing": [
                {
                    "key": k,
                    "required": any(not r.has_default for r in by_key[k]),
                    "locations": [f"{_rel(r.file, root)}:{r.line}" for r in by_key[k]],
                }
                for k in missing
            ],
            "unused": [{"key": k, "line": env_data.keys[k]} for k in unused],
            "duplicates": duplicates,
            "added": added,
            "ok": not has_error,
        }
        print(json.dumps(payload, indent=2))
        return 1 if has_error else 0

    rel_env = _rel(target_env, root)
    if added:
        print(f"Added {len(added)} missing key(s) to {rel_env}: {', '.join(added)}")
    if missing:
        print(f"Missing in {rel_env} ({len(missing)}):")
        for k in missing:
            locs = ", ".join(f"{_rel(r.file, root)}:{r.line}" for r in by_key[k][:3])
            req = "required" if any(not r.has_default for r in by_key[k]) else "optional"
            print(f"  - {k} ({req}) <- {locs}")
    if unused:
        label = "Unused in code (error under --strict)" if strict else "Unused in code (warning)"
        print(f"{label} ({len(unused)}):")
        for k in unused:
            print(f"  - {k} ({rel_env}:{env_data.keys[k]})")
    if duplicates:
        print(f"Duplicate keys in {rel_env} ({len(duplicates)}):")
        for k, lines in duplicates.items():
            print(f"  - {k} (lines {', '.join(map(str, lines))})")
    if not missing and not unused and not duplicates:
        print(f"OK: {len(by_key)} code env var(s) in sync with {rel_env}.")

    return 1 if has_error else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envpatrol",
        description="Catch .env.example drift by AST-scanning Python code.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="Compare Python env var usage against .env.example.")
    check.add_argument("path", nargs="?", default=".", help="Project root to scan (default: .)")
    check.add_argument("--env-file", default=None, help="Path to env template file")
    check.add_argument("--strict", action="store_true", help="Fail on unused or duplicate keys too")
    check.add_argument("--fix", action="store_true", help="Append missing keys to the env file")
    check.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    check.add_argument("--ignore", action="append", default=None, help="Env var name(s) to ignore")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check":
        return run_check(
            root=Path(args.path).resolve(),
            env_file=args.env_file,
            strict=args.strict,
            fix=args.fix,
            as_json=args.as_json,
            ignore=args.ignore,
        )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
