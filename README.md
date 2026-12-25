# envpatrol

Catch `.env.example` drift before it breaks production. `envpatrol` AST-scans your Python codebase for environment variable references (`os.getenv`, `os.environ`, and `pydantic-settings` `BaseSettings`) and checks them against `.env.example`.

## Why `envpatrol`?

Syntax linters only check whether `.env` is formatted nicely. `envpatrol` checks whether your **code** and your **`.env.example`** actually agree:

- **Missing keys:** Flags `os.getenv("STRIPE_KEY")` / `os.environ["DATABASE_URL"]` / `BaseSettings` fields that were never added to `.env.example` (with exact `file:line` and `required`/`optional` status).
- **Unused keys:** Warns (or fails with `--strict`) on stale keys sitting in `.env.example` that no code reads anymore.
- **Duplicate keys:** Catches duplicate definitions in `.env.example`.
- **Auto-fix:** `--fix` appends missing keys to `.env.example` without clobbering your existing comments.
- **Zero runtime dependencies:** Pure Python 3.10+ standard library.

## Quickstart

```bash
pip install envpatrol
envpatrol check
```

Common flags:

```bash
envpatrol check --strict           # Fail on unused or duplicate keys too
envpatrol check --fix              # Append missing keys to .env.example
envpatrol check --json             # Machine-readable JSON output for CI
envpatrol check --ignore CI,DEBUG  # Ignore extra env var names
envpatrol check --env-file .env.template
```

## GitHub Action

Drop this into `.github/workflows/envpatrol.yml`:

```yaml
name: Env Sync
on: [pull_request]
jobs:
  envpatrol:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: xanarstic/envpatrol@v1
        with:
          strict: "true"
```

## Pre-commit

```yaml
repos:
  - repo: https://github.com/xanarstic/envpatrol
    rev: v0.1.0
    hooks:
      - id: envpatrol
```

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for setup and ideas (e.g., `environ.get` aliases, `starlette.config.Config`, `dynaconf`, or `docker-compose.yml` env scanners).
