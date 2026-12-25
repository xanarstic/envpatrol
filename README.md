<p align="center">
  <img src="assets/logo.svg" alt="envpatrol logo" width="680" />
</p>

<p align="center">
  <a href="https://github.com/xanarstic/envpatrol/actions/workflows/ci.yml">
    <img src="https://github.com/xanarstic/envpatrol/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/dependencies-zero-10b981" alt="Zero Dependencies" />
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT License" />
  </a>
</p>

<p align="center">
  <strong>Stop shipping broken deploys from missing <code>.env.example</code> keys.</strong><br/>
  <code>envpatrol</code> AST-scans your Python codebase and verifies it stays in sync with your env template.
</p>

<p align="center">
  <img src="assets/demo.svg" alt="envpatrol terminal demo" width="720" />
</p>

---

## Why `envpatrol`?

Format linters (like `dotenv-linter`) only check `.env` syntax—they don't know what your **application code** actually reads. `envpatrol` bridges that gap:

| Check | Syntax-only `.env` linters | `envpatrol` |
| :--- | :---: | :---: |
| Catch keys read in code (`os.getenv`, `os.environ`) missing from `.env.example` | ❌ | ✅ |
| Parse `pydantic-settings` `BaseSettings` (`env_prefix`, `Field` aliases) | ❌ | ✅ |
| Report exact `file:line` and `required` vs `optional` status | ❌ | ✅ |
| Flag stale/unused keys left in `.env.example` | ❌ | ✅ |
| Detect duplicate keys in `.env.example` | ✅ | ✅ |
| Auto-append missing keys (`--fix`) preserving comments | ❌ | ✅ |
| Zero runtime dependencies (pure Python stdlib) | — | ✅ |

---

## Quickstart

```bash
pip install envpatrol
envpatrol check
```

### Common Commands

```bash
envpatrol check                     # Check current repo (exits 1 if keys are missing)
envpatrol check --strict            # Also fail on unused or duplicate keys
envpatrol check --fix               # Append missing keys to .env.example safely
envpatrol check --json              # Machine-readable JSON output for CI scripts
envpatrol check --ignore CI,DEBUG   # Ignore specific env var names
envpatrol check --env-file .env.template
```

<details>
<summary>Example <code>--json</code> output</summary>

```json
{
  "env_file": ".env.example",
  "missing": [
    {
      "key": "STRIPE_SECRET_KEY",
      "required": true,
      "locations": ["src/billing.py:14"]
    }
  ],
  "unused": [
    {
      "key": "LEGACY_API_KEY",
      "line": 5
    }
  ],
  "duplicates": {},
  "added": [],
  "ok": false
}
```

</details>

---

## GitHub Action

Drop this into `.github/workflows/envpatrol.yml` to block PRs that forget to update `.env.example`:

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

---

## Pre-commit Hook

```yaml
repos:
  - repo: https://github.com/xanarstic/envpatrol
    rev: v0.1.0
    hooks:
      - id: envpatrol
```

---

## What It Scans

- `os.getenv("KEY")` and `os.getenv("KEY", default=...)`
- `os.environ["KEY"]` (reads only; ignores `os.environ["KEY"] = ...` writes)
- `os.environ.get("KEY", ...)`
- `pydantic-settings` `BaseSettings` subclasses (including `model_config = SettingsConfigDict(env_prefix=...)`, v1 `Config.env_prefix`, and `Field(validation_alias=...)`)
- Automatically skips `.venv`, `venv`, `node_modules`, `__pycache__`, `dist`, `build`, and standard OS/CI vars (`PATH`, `HOME`, `CI`, `PYTHONPATH`, etc.).

---

## Contributing

Contributions are welcome—see [CONTRIBUTING.md](CONTRIBUTING.md) for local setup and open areas (`starlette.config`, `decouple`, `docker-compose.yml`, SARIF output, etc.).
