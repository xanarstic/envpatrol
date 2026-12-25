# Contributing to envpatrol

Thank you for contributing! `envpatrol` is designed with small, modular scanners so adding support for new patterns is straightforward.

## Local Setup

```bash
git clone https://github.com/xanarstic/envpatrol.git
cd envpatrol
pip install -e ".[dev]"
pytest -q
ruff check src tests
ruff format --check src tests
```

## Good Areas to Contribute

- Additional Python config patterns (`starlette.config.Config`, `decouple.config`, `environs.Env`)
- `docker-compose.yml` / Dockerfile `ENV` cross-checking
- Output formatters (SARIF, GitHub Actions annotations)
- Edge-case tests in `tests/`
